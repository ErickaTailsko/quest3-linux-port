"""Check Linux exec visibility across two virtual CPUs, not physical PoC."""
import argparse
import json
import os
from pathlib import Path
import subprocess

import receipt
import run


def build(out):
    programs = {'exec-check': [], 'marker-a': ['-DMARKER=42'], 'marker-b': ['-DMARKER=43']}
    for name, flags in programs.items():
        subprocess.run(['aarch64-linux-gnu-gcc', '-O2', '-Wall', '-Wextra', '-Werror',
                        '-static', '-mbranch-protection=standard', '-Wl,-z,noexecstack',
                        '-Wl,--build-id=none', '-s', *flags, run.HERE / 'exec-check.c',
                        '-o', out / name], check=True)
    a, b = [(out / name).read_bytes() for name in ('marker-a', 'marker-b')]
    diff = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    sections = subprocess.check_output(['aarch64-linux-gnu-objdump', '-h', out / 'marker-a'],
                                       text=True).splitlines()
    text, = [line.split() for line in sections if line.split()[1:2] == ['.text']]
    start, size = int(text[5], 16), int(text[2], 16)
    if len(a) != len(b) or len(diff) != 1 or not start <= diff[0] < start + size:
        raise ValueError('expected one changed byte in .text')
    return ''.join(name + '\n' for name in programs).encode()


def verify(data):
    found = [line.split(b'vm-exec: ', 1)[1] for line in data.splitlines() if b'vm-exec: ' in line]
    expected = [f'step={i} writer={cpu} runner={1-cpu} result={42+i%2}'.encode()
                for i, cpu in enumerate((0, 0, 1, 1))]
    if found != expected:
        raise ValueError('missing or inconsistent exec results')
    return [line.decode() for line in found]


def experiment(out):
    run.verify_config()
    out.mkdir(mode=0o700)
    archive = run.prepare(out, exec_check=True)
    serial = run.run(out, archive)
    report = run.verify(serial)
    data = receipt.decode(serial, report, run.RELEASE)
    (out / 'received.log').write_bytes(data)
    report.update(steps=verify(data), image_sha256=run.digest(run.IMAGE),
                  initrd_sha256=run.digest(archive), serial_sha256=run.digest(out / 'serial.log'),
                  markers=[run.digest(out / name) for name in ('marker-a', 'marker-b')])
    (out / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    os.umask(0o077)
    print(json.dumps(experiment(parser.parse_args().out.resolve())))
