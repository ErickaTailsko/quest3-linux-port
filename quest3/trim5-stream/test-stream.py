#!/usr/bin/env python3
"""Host-only sealed sources and independent readback for the ARM64 stream core."""
from contextlib import ExitStack
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
JOINT = HERE.parent / 'trim5-joint-fit'
stage = runpy.run_path(str(HERE.parent / 'trim5-staging/test-stage.py'))


def sources():
    checked = stage['checked']
    image = checked('.work/usb-trim5-build-out/arch/arm64/boot/Image', 22643200,
                    'eb451e39efe78901cbb6074e3f7e9c676ce167d0642189bd423daf75ff6d786f')
    initrd = checked('quest3/usb-minimal/quest3-usb2-minimal.cpio.gz', 595037,
                     '32dce3695e184dbea3738c0750d76ae211fe19b564cc23e83375cad04d19e34e')
    dt = checked('private-diagnostics/buddy-imagefit-dtb-capture-06/usb2.private.dtb', 698940,
                 '77f09b272ff7736846a3d744c8af60b7af7289363da6dafccb5cf8010cf78436')
    prepared, args = runpy.run_path(str(stage['LAYOUT'] / 'prepare-bootargs.py'))['prepare'](dt)
    assert 'rdinit=/init' in args.split()
    rewrite = stage['fdtcheck'].rewrite
    keys = [('/chosen', 'linux,initrd-' + s) for s in ('start', 'end')]
    template = rewrite(prepared, {k: bytes(8) for k in keys})
    for key, off in zip(keys, (3824, 3804)):
        assert rewrite(template, {key: b'\xff' * 8}) == template[:off] + b'\xff' * 8 + template[off+8:]
    return image, initrd, template


def run(real):
    mocks = (JOINT / 'test-joint.c').read_text().split('int main(void)')[0]
    with tempfile.TemporaryDirectory(dir='/tmp/opencode') as tmp, ExitStack() as stack:
        exe = Path(tmp) / 'stream'
        subprocess.run(['cc', '-DOPENSSL_API_COMPAT=0x10100000L', '-Wall', '-Wextra',
                        '-Werror', '-fsanitize=undefined', '-fno-sanitize-recover=all',
                        str(HERE / 'test-review.c'), '-o', str(exe), '-lcrypto'], check=True)
        subprocess.run([exe], timeout=15, check=True, stdout=sys.stderr)
        subprocess.run(['cc', '-D_GNU_SOURCE', '-DOPENSSL_API_COMPAT=0x10100000L',
                        '-I', str(HERE), '-I', str(JOINT), '-Wall', '-Wextra', '-Werror',
                        '-fsanitize=undefined', '-fno-sanitize-recover=all', '-x', 'c', '-',
                        '-o', str(exe), '-lcrypto'], input=mocks + (HERE / 'fixture.c').read_text(),
                       text=True, check=True)
        if not real:
            subprocess.run([exe], timeout=15, check=True)
            print('PASS stream: stale layout, ownership loss, sequence, length, digest and replay')
            return
        image, initrd, template = sources()
        fds = []
        for blob in (image, initrd, template):
            fd = os.memfd_create('host-test', os.MFD_ALLOW_SEALING | os.MFD_CLOEXEC)
            stack.callback(os.close, fd)
            if os.write(fd, blob) != len(blob):
                raise IOError('short memfd write')
            fcntl.fcntl(fd, fcntl.F_ADD_SEALS, fcntl.F_SEAL_WRITE | fcntl.F_SEAL_GROW |
                        fcntl.F_SEAL_SHRINK | fcntl.F_SEAL_SEAL)
            fds.append(fd)
        output = subprocess.check_output([exe, *map(str, fds)], pass_fds=fds, timeout=60)
        start = (4 << 30) + 128 * (2 << 20)  # synthetic fixture only
        bound = stage['bind'](template, start, start + len(initrd), len(initrd))
        stage['verify'](output, (image, initrd, bound))
        print(json.dumps(dict(host_only=True, sealed_sources=3, scratch_bytes=4096,
                              staged_pages=len(output)//4096, verified_bytes=len(output),
                              injected_corruptions_rejected=5, independent_readback=True,
                              device_written=False, boot_ready=False)))


if __name__ == '__main__':
    if sys.argv[1:] not in ([], ['--real']):
        raise SystemExit('usage: test-stream.py [--real]')
    run(bool(sys.argv[1:]))
