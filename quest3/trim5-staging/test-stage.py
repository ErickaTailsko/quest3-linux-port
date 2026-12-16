#!/usr/bin/env python3
"""Exercise staging in ordinary host arrays. No device or physical mappings."""
import hashlib
import json
from pathlib import Path
import runpy
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
JOINT = HERE.parent / 'trim5-joint-fit'
LAYOUT = HERE.parent / 'layout-review'
sys.path.insert(0, str(LAYOUT))
import fdtcheck


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked(path, size, sha):
    data = (ROOT / path).read_bytes()
    if len(data) != size or digest(data) != sha:
        raise ValueError('unexpected staging input: ' + path)
    return data


def bind(template, start, end, size):
    if not start or start % (2 << 20) or end != start + size or end > 1 << 48:
        raise ValueError('invalid initrd interval')
    nodes, reservations, cpu = fdtcheck.read(template)
    changes = {}
    for suffix, value in [('start', start), ('end', end)]:
        key = 'linux,initrd-' + suffix
        if len(nodes['/chosen'][key]) != 8:
            raise ValueError('unexpected DT field width')
        changes['/chosen', key] = nodes['/chosen'][key] = struct.pack('>Q', value)
    result = fdtcheck.rewrite(template, changes)
    if (len(result) != 698776 or int.from_bytes(result[4:8], 'big') != len(result)
            or fdtcheck.read(result) != (nodes, reservations, cpu)):
        raise ValueError('unexpected DT changes')
    return result


def verify(data, payloads):
    offset = 0
    for payload, size in zip(payloads, (24248320, 598016, 700416)):
        chunk = data[offset:offset + size]
        if (len(chunk) != size or chunk[:len(payload)] != payload
                or digest(chunk[:len(payload)]) != digest(payload) or any(chunk[len(payload):])):
            raise ValueError('readback mismatch')
        offset += size
    if len(data) != offset:
        raise ValueError('readback length mismatch')


def run(real):
    if real:
        image = checked('.work/usb-trim5-build-out/arch/arm64/boot/Image', 22643200,
                        'eb451e39efe78901cbb6074e3f7e9c676ce167d0642189bd423daf75ff6d786f')
        initrd = checked('quest3/usb-minimal/quest3-usb2-minimal.cpio.gz', 595037,
                         '32dce3695e184dbea3738c0750d76ae211fe19b564cc23e83375cad04d19e34e')
        dt = checked('private-diagnostics/buddy-imagefit-dtb-capture-06/usb2.private.dtb', 698940,
                     '77f09b272ff7736846a3d744c8af60b7af7289363da6dafccb5cf8010cf78436')
        assert image[56:60] == b'ARM\x64' and struct.unpack_from('<QQQ', image, 8) == (0, 24248320, 10)
        template, args = runpy.run_path(str(LAYOUT / 'prepare-bootargs.py'))['prepare'](dt)
        assert 'rdinit=/init' in args.split() and len(template) == 698776
    else:
        image, initrd = b'I' * 22643200, b'R' * 595037
    fixture = (JOINT / 'test-joint.c').read_text()
    assert fixture.count('int main(void)') == 1
    src = fixture.split('int main(void)')[0] + (HERE / 'stage-host.c').read_text()
    with tempfile.TemporaryDirectory(dir='/tmp/opencode') as tmp:
        exe = Path(tmp) / 'stage'
        subprocess.run(['cc', '-I', str(JOINT), '-Wall', '-Wextra', '-Werror',
                        '-fsanitize=undefined', '-fno-sanitize-recover=all',
                        '-o', str(exe), '-x', 'c', '-'], input=src, text=True, check=True)
        for fault in ([0] if real else range(8)):
            with subprocess.Popen([exe, str(fault)], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
                start, end = map(int, proc.stdout.readline().split())
                assert start > 2**32 and end - start == len(initrd)
                target = bind(template, start, end, len(initrd)) if real else b'D' * 698776
                payloads = image, initrd, target
                wire = b''.join(payloads)
                if fault == 5:
                    wire = wire[:-1]
                elif fault == 6:
                    wire += b'X'
                output, _ = proc.communicate(b'' if fault in (4, 7) else wire, timeout=30)
                if fault:
                    assert proc.returncode == (fault if fault in (4, 7) else 3)
                    assert not output
                    continue
                assert proc.returncode == 0
                verify(output, payloads)
                if not real:
                    altered = bytearray(output)
                    for index in (len(image) - 1, len(image), len(output) - 1):
                        altered[index] ^= 1
                        try:
                            verify(altered, payloads)
                        except ValueError:
                            pass
                        else:
                            raise AssertionError('readback corruption accepted')
                        altered[index] ^= 1
    print(json.dumps(dict(real_files=real, host_only=True, payload_bytes=sum(map(len, payloads)),
                          staged_bytes=24248320 + 598016 + 700416, readback_verified=True,
                          verified_before_release=True, synthetic_grants_released=True,
                          zero_bytes=25546752 - sum(map(len, payloads)),
                          quest_staged=False, boot_ready=False)))


if __name__ == '__main__':
    if sys.argv[1:] not in ([], ['--real']):
        raise SystemExit('usage: test-stage.py [--real]')
    run(bool(sys.argv[1:]))
