"""QEMU-only serial + USB ECM test. No physical USB attachment or network adapter."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import subprocess
import sys
import time

import receipt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = HERE.parent / 'usb-minimal'
RELEASE = '5.10.246-gd7102a837402-q3-virt-ecm3'
BUILD = ROOT / '.work/trim5-virt-ecm-03'
IMAGE = BUILD / 'arch/arm64/boot/Image'
OPTIONS = ('SERIAL_AMBA_PL011 SERIAL_AMBA_PL011_CONSOLE USB_DUMMY_HCD USB_USBNET '
           'USB_NET_CDCETHER MII NET_NS').split()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_config():
    base = HERE.parent / 'configs/usb-trim5.config'
    if digest(base) != '837d3180318f588ee6abb08dee4685ccc3c00d06403a44dbdbd4071f6121ecf0':
        raise ValueError('unexpected base configuration')
    config = BUILD / '.config'
    if digest(config) != '38073b2b22e47d30e2576ff0aac3962ad2fc59ad6ae6a448ed584e207d6999df':
        raise ValueError('unexpected virtual profile')
    lines = config.read_text().splitlines()
    protections = ['CFI_CLANG', 'SHADOW_CALL_STACK', 'LTO_CLANG_FULL', 'MODVERSIONS',
                   'ARM64_PTR_AUTH', 'ARM64_BTI_KERNEL']
    if not all('CONFIG_' + opt + '=y' in lines for opt in OPTIONS + protections):
        raise ValueError('virtual driver or protection missing')
    return sorted(line for line in set(lines) - set(base.read_text().splitlines())
                  if line.startswith(('CONFIG_', '# CONFIG_')))


def prepare(out, views=False, attributes=False, exec_check=False, readers=False, diagnostic=None,
            overlap=False):
    if overlap and not readers:
        raise ValueError('overlap requires readers')
    view_flags = []
    if diagnostic is not None:
        if not views or not attributes or not 0 < len(diagnostic) <= 2 << 20 or len(diagnostic) % 4096 == 0:
            raise ValueError('expected diagnostic with a partial last page')
        (out / 'diagnostic.gz').write_bytes(diagnostic)
        (out / 'diagnostic.gz').chmod(0o400)
        view_flags.append(f'-DDIAGNOSTIC_BYTES={len(diagnostic)}')
    busybox = SOURCE / 'busybox-arm64'
    if digest(busybox) != '7a6bb12f290c7b74f270a819594a90b4206c675cf47e4439ebc91f78f0d96076':
        raise ValueError('unexpected BusyBox')
    if digest(SOURCE / 'init') != 'b40c096edc90205326d142108ee0c57c0372045cef93e971c52c8f842f280dc3':
        raise ValueError('unexpected init source')
    script = (SOURCE / 'init').read_text()
    prefix = script[:script.index('dt=/sys/firmware/')]
    gadget = script[script.index('g=/config/usb_gadget/'):script.index('# Development shell')]
    init = (prefix.replace('exec >/dev/kmsg', 'exec >/dev/console') +
            f'[ "$(uname -r)" = {RELEASE} ] || fail vm-release\n' +
            gadget.replace('a600000.dwc3', 'dummy_udc.0') + (HERE / 'check.sh').read_text())
    if 'telnet' in init or 'dummy_udc.0 ] || fail unexpected-UDC' not in init:
        raise ValueError('invalid VM init')
    if views:
        anchor = 'dmesg > /tmp/source.log'
        if init.count(anchor) != 1:
            raise ValueError('missing diagnostic anchor')
        init = init.replace(anchor, '''/views || fail views
for name in Image initrd dtb; do
    sum=$(sha256sum "/tmp/$name.view") || fail view-hash
    echo "vm-view: $name ${sum%% *}" > /dev/kmsg || fail view-report
done
''' + anchor)
    if attributes:
        if not views:
            raise ValueError('attributes requires views')
        init = init.replace('/views || fail views', '/views --attributes >/dev/kmsg || fail views')
    if diagnostic is not None:
        anchor = 'for name in Image initrd dtb; do'
        if init.count(anchor) != 1:
            raise ValueError('missing raw digest anchor')
        init = init.replace(anchor, '''raw=$(sha256sum /diagnostic.gz) || fail raw-hash
echo "vm-archive: sha256=${raw%% *}" >/dev/kmsg || fail raw-report
''' + anchor)
    if readers:
        if not views:
            raise ValueError('readers requires views')
        anchor = 'dmesg > /tmp/source.log || fail dmesg'
        if init.count(anchor) != 1:
            raise ValueError('missing reader diagnostic anchor')
        if overlap:
            if init.count('/transfer "$peer"') != 1:
                raise ValueError('missing ECM anchor')
            init = init.replace('/transfer "$peer"', '/transfer "$peer" --overlap')
        else:
            init = init.replace(anchor, '/readers >/tmp/readers.log || fail readers\n' + anchor +
                                '\ncat /tmp/readers.log >> /tmp/source.log || fail append-readers')
    if exec_check:
        anchor = 'dmesg > /tmp/source.log'
        if init.count(anchor) != 1:
            raise ValueError('missing exec diagnostic anchor')
        init = init.replace(anchor, '/exec-check >/dev/kmsg || fail exec-check\n' + anchor)
    (out / 'init').write_text(init)
    shutil.copyfile(SOURCE / 'build.py', out / 'build.py')
    baseline = out / 'base.cpio.gz'
    subprocess.run([sys.executable, out / 'build.py', '--busybox', busybox, '--out', baseline],
                   check=True, stdout=subprocess.DEVNULL)
    subprocess.run(['aarch64-linux-gnu-gcc', '-O2', '-Wall', '-Wextra', '-Werror', '-static',
                    '-mbranch-protection=standard', '-Wl,-z,noexecstack', '-s', HERE / 'transfer.c',
                    '-o', out / 'transfer'], check=True)
    if views:
        subprocess.run(['aarch64-linux-gnu-gcc', '-O2', '-Wall', '-Wextra', '-Werror', '-static',
                        '-mbranch-protection=standard', '-Wl,-z,noexecstack', '-s', *view_flags, HERE / 'views.c',
                        '-o', out / 'views'], check=True)
    entries = b'transfer\nviews\n' if views else b'transfer\n'
    if diagnostic is not None:
        entries += b'diagnostic.gz\n'
    if readers:
        subprocess.run(['aarch64-linux-gnu-gcc', '-O2', '-Wall', '-Wextra', '-Werror', '-static',
                        '-mbranch-protection=standard', '-Wl,-z,noexecstack', '-s', HERE / 'readers.c',
                        '-o', out / 'readers'], check=True)
        entries += b'readers\n'
    if exec_check:
        from exec_check import build
        entries += build(out)
    overlay = subprocess.check_output(['cpio', '--quiet', '-o', '-H', 'newc', '--owner=0:0',
                                       '--reproducible'], cwd=out, input=entries)
    archive = out / 'vm.cpio.gz'
    archive.write_bytes(gzip.compress(gzip.decompress(baseline.read_bytes()) + overlay, mtime=0))
    return archive


def run(out, archive, mte=None, cpus=2):
    if (BUILD / 'include/config/kernel.release').read_text().strip() != RELEASE:
        raise ValueError('wrong build release')
    if RELEASE.encode() not in IMAGE.read_bytes():
        raise ValueError('wrong Image')
    if mte not in (None, 'on', 'off'):
        raise ValueError('invalid MTE mode')
    if cpus not in (2, 6):
        raise ValueError('invalid VM size')
    machine = 'virt,gic-version=3' + (',mte=' + mte if mte else '')
    cmd = ['qemu-system-aarch64', '-nodefaults', '-nic', 'none', '-monitor', 'none',
           '-display', 'none', '-serial', 'stdio', '-accel', 'tcg', '-cpu', 'max',
           '-machine', machine, '-smp', str(cpus), '-m', '1G', '-no-reboot',
           '-kernel', str(IMAGE), '-initrd', str(archive),
           '-append', 'console=ttyAMA0,115200 earlycon rdinit=/init loglevel=7 panic=-1']
    raw = bytearray()
    with (out / 'serial.log').open('xb') as log, selectors.DefaultSelector() as sel, \
            subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT) as proc:
        sel.register(proc.stdout, selectors.EVENT_READ)
        deadline = time.monotonic() + 55
        try:
            while len(raw) < 3 * 1024 * 1024 and time.monotonic() < deadline and sel.select(max(0, deadline - time.monotonic())):
                chunk = os.read(proc.stdout.fileno(), 8192)
                if not chunk:
                    break
                log.write(chunk)
                raw.extend(chunk)
                if re.search(rb'(vm-ecm: PASS|q3-ram: FAILED: [^\r\n]+|Kernel panic[^\r\n]*)\r?\n', raw[-9216:]):
                    break
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                raise
    return bytes(raw).replace(b'\r', b'')


def verify(log):
    ordered = [b'Linux version ' + RELEASE.encode(), b'Run /init as init process',
               b'q3-ram: USB2 peripheral RAM-only init reached: ' + RELEASE.encode(),
               b'driver=cdc_ether speed=high-speed', b'vm-ecm: transferred=',
               b'vm-ecm: sha256=', b'vm-ecm: PASS\n']
    indexes = [log.find(marker) for marker in ordered]
    if sorted(set(indexes)) != indexes or indexes[0] < 0 or any(
            marker in log for marker in (b'Kernel panic', b'Internal error:', b'FAILED:', b'BUG:',
                                         b'CFI failure', b'Oops:')):
        raise ValueError('missing or invalid milestones; inspect serial.log')
    sizes = re.findall(rb'^vm-ecm: transferred=(\d+)$', log, re.M)
    results = re.findall(rb'^vm-ecm: sha256=([0-9a-f]{64}) tx=(\d+) rx=(\d+)$', log, re.M)
    if len(sizes) != 2 or sizes[0] != sizes[1] or not 4096 <= int(sizes[0]) <= 1048576:
        raise ValueError('inconsistent sender and receiver byte counts')
    if (len(results) != 1 or min(map(int, results[0][1:])) <= 2
            or log.count(b'vm-ecm: PASS\n') != 1 or not log.endswith(b'vm-ecm: PASS\n')):
        raise ValueError('missing digest or packet counters')
    sha, tx, rx = results[0]
    return dict(log_bytes=int(sizes[0]), log_sha256=sha.decode(), tx_packets=int(tx),
                rx_packets=int(rx), emulated_ecm=True, physical_usb_verified=False,
                quest_boot_verified=False, cache_publication_proven=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--views', action='store_true', help='verify shared synthetic page spans')
    args = parser.parse_args()
    os.umask(0o077)
    target = args.out.resolve()
    target.mkdir(mode=0o700)
    delta = verify_config()
    initrd = prepare(target, args.views)
    serial = run(target, initrd)
    result = verify(serial)
    received = receipt.decode(serial, result, RELEASE)
    (target / 'received.log').write_bytes(received)
    result['host_receipt_verified'] = True
    if args.views:
        import views
        result['synthetic_views'] = views.verify(received)
    result.update(release=RELEASE, image_sha256=digest(IMAGE), initrd_sha256=digest(initrd),
                  serial_sha256=digest(target / 'serial.log'), config_delta=delta)
    (target / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))
