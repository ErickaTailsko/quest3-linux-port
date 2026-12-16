#!/usr/bin/env python3
"""Boot the pinned Image and initramfs on QEMU virt only; extract VM ramoops."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

repo = Path(__file__).resolve().parents[2]
image = repo / '.work/usb-trim4-build-out/arch/arm64/boot/Image'
initrd = repo / 'quest3/usb-minimal/quest3-usb2-minimal.cpio.gz'
release = '5.10.246-gd7102a837402-q3-usb-trim4-size'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--out', required=True, type=Path)
parser.add_argument('--trim5', action='store_true', help='use the verified headers-free candidate')
parser.add_argument('--diagnostic-init', action='store_true',
                    help='build a separate initramfs with early failure logging')
args = parser.parse_args()
out = args.out.resolve()
out.mkdir(mode=0o700)
image_hash = '05fdc8f56f51aa8a239ba31cab53db8b94d8dd80b4583de13162dfeaeed2da04'
if args.trim5:
    report = json.loads(Path(__file__).with_name('trim5-verification.json').read_text())
    release = '5.10.246-gd7102a837402-q3-usb-trim5'
    if report['kernel_release'] != release or not report['artifact_checks_passed']:
        raise ValueError('trim5 verification mismatch')
    image = repo / '.work/usb-trim5-build-out/arch/arm64/boot/Image'
    image_hash = report['image_sha256']
for path, expected in (
        (image, image_hash),
        (initrd, '32dce3695e184dbea3738c0750d76ae211fe19b564cc23e83375cad04d19e34e')):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError('unexpected input: ' + path.name)

if args.diagnostic_init:
    source = initrd.parent
    shutil.copyfile(source / 'build.py', out / 'build.py')
    original = (source / 'init').read_text()
    def build(dest):
        subprocess.run([sys.executable, out / 'build.py', '--busybox',
                        source / 'busybox-arm64', '--out', dest], check=True,
                       stdout=subprocess.DEVNULL)

    (out / 'init').write_text(original)
    build(out / 'baseline.cpio.gz')
    baseline = (out / 'baseline.cpio.gz').read_bytes()
    # Check the entire newc stream, including metadata and padding. The host
    # gzip encoder can differ from the one used to build the original.
    if gzip.decompress(baseline) != gzip.decompress(initrd.read_bytes()):
        raise ValueError('initramfs sources do not reproduce the pinned newc stream')
    old = 'fail() { echo "q3-ram: FAILED: $*" >/dev/console; while :; do sleep 60; done; }'
    new = '''fail() {
    if [ -c /dev/kmsg ]; then
        echo "q3-ram: FAILED: $*" >/dev/kmsg
    fi
    echo "q3-ram: FAILED: $*" >/dev/console
    while :; do sleep 60; done
}'''
    if original.count(old) != 1:
        raise ValueError('unexpected failure handler')
    (out / 'init').write_text(original.replace(old, new))
    initrd = out / 'diagnostic.cpio.gz'
    build(initrd)

base = ['qemu-system-aarch64', '-nodefaults', '-nic', 'none', '-display', 'none',
        '-accel', 'tcg', '-cpu', 'max', '-m', '1G', '-smp', '2', '-no-reboot']
machine = 'virt,gic-version=3'
dt = out / 'virt.dtb'
subprocess.run(base + ['-machine', machine + ',dumpdtb=virt.dtb'], cwd=out,
               check=True, timeout=15)
# Only the synthetic QEMU virt memory map. Never accept a device DT or RAM address.
if subprocess.check_output(['fdtget', '-tx', dt, '/memory@40000000', 'reg']).split() != [
        b'0', b'40000000', b'0', b'40000000']:
    raise ValueError('unexpected virtual machine RAM')
reserved = '/reserved-memory'
node = reserved + '/ramoops@7f800000'
for name in (reserved, node):
    subprocess.run(['fdtput', '-c', dt, name], check=True)
for name, key, values in (
        (reserved, '#address-cells', ['2']), (reserved, '#size-cells', ['2']),
        (reserved, 'ranges', []), (node, 'reg', ['0', '7f800000', '0', '100000']),
        (node, 'console-size', ['100000'])):
    subprocess.run(['fdtput', '-tx', dt, name, key, *values], check=True)
subprocess.run(['fdtput', '-ts', dt, node, 'compatible', 'ramoops'], check=True)

with tempfile.TemporaryDirectory(dir='/tmp/opencode') as tmp:
    ram = Path(tmp) / 'virt-ram'
    cmd = base + ['-machine', machine + ',memory-backend=ram', '-object',
                  f'memory-backend-file,id=ram,size=1G,mem-path={ram},share=on',
                  '-kernel', str(image), '-initrd', str(initrd), '-dtb', str(dt),
                  '-append', 'rdinit=/init loglevel=8 panic=-1']
    with (out / 'qemu.log').open('xb') as log, subprocess.Popen(
            cmd, stdin=subprocess.DEVNULL, stdout=log, stderr=log) as proc:
        try:
            proc.wait(timeout=15)
            raise RuntimeError('VM exited early; inspect qemu.log')
        except subprocess.TimeoutExpired:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                raise
    with ram.open('rb') as f:
        f.seek(0x7f800000 - 0x40000000)
        buf = f.read(0x100000)
    (out / 'console.bin').write_bytes(buf)
signature, start, size = struct.unpack_from('<III', buf)
if signature != 0x43474244 or not 0 < size < len(buf) - 12 or start != size:
    raise ValueError('missing, wrapped or invalid VM console record')
console = buf[12:12 + size]
(out / 'console.log').write_bytes(console)
markers = [b'Run /init as init process', b'q3-ram: USB2 peripheral RAM-only init reached: ' +
           release.encode()]
if not 0 <= console.find(markers[0]) < console.find(markers[1]):
    raise RuntimeError('no ordered kernel and BusyBox milestones in VM console')
if any(text in console for text in (b'Kernel panic', b'Internal error:', b'ECM ready')):
    raise RuntimeError('unexpected VM state')
diagnostic = args.diagnostic_init
if diagnostic and console.find(b'q3-ram: FAILED: DT-role') <= console.find(markers[1]):
    raise RuntimeError('missing explicit USB role failure in diagnostic VM log')
result = dict(platform='QEMU virt TCG', release=release, original_initrd=not diagnostic,
              image_sha256=image_hash,
              initrd_sha256=hashlib.sha256(initrd.read_bytes()).hexdigest(),
              explicit_dt_role_failure=b'q3-ram: FAILED: DT-role' in console,
              busybox_init_reached=True, vm_console_bytes=size, quest_boot_proven=False,
              usb_ecm_verified=False, quest_log_retention_verified=False)
if diagnostic:
    result.update(baseline_newc_identical=True, baseline_gzip_identical=(
        hashlib.sha256(baseline).hexdigest() ==
        '32dce3695e184dbea3738c0750d76ae211fe19b564cc23e83375cad04d19e34e'))
(out / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
