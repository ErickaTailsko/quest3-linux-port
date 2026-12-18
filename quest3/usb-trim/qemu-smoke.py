#!/usr/bin/env python3
"""Boot the pinned Image and initramfs on QEMU virt only; extract VM ramoops."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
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
parser.add_argument('--cache-el0', choices=('off', 'on'),
                    help='run the pinned EL0 sample with virtual MTE off/on')
parser.add_argument('--pstore-check', choices=('empty', 'previous', 'pair', 'wrapped', 'split'),
                    help='check guest pstore with blank, pinned or shared two-boot VM RAM')
parser.add_argument('--watchdog-class', action='store_true',
                    help='observe only virtual sysfs metadata in both split-layout boots')
parser.add_argument('--watchdog-files', action='store_true',
                    help='include two inert trim5 files and verify their hashes in both VMs')
parser.add_argument('--metadata-busybox', type=Path,
                    help='use the verified modinfo/lsmod BusyBox build in the fixture test')
parser.add_argument('--six-cpus', action='store_true', help='check six virtual CPUs in both split boots')
parser.add_argument('--vm-smc', action='store_true', help='use QEMU virt virtualization=on for PSCI via SMC')
parser.add_argument('--vm-pty', action='store_true', help='test a local BusyBox PTY on both virtual boots')
parser.add_argument('--devpts-busybox', type=Path, help='use the Unix98 BusyBox in the VM PTY test')
args = parser.parse_args()
if args.devpts_busybox and not args.vm_pty:
    parser.error('--devpts-busybox requires --vm-pty')
if args.vm_pty and (not args.six_cpus or args.watchdog_files):
    parser.error('--vm-pty requires --six-cpus without module fixtures')
if args.vm_smc and not args.six_cpus:
    parser.error('--vm-smc requires --six-cpus')
if args.six_cpus and args.pstore_check != 'split':
    parser.error('--six-cpus requires --pstore-check split')
if args.metadata_busybox and not args.watchdog_files:
    parser.error('--metadata-busybox requires --watchdog-files')
if args.watchdog_files and not args.watchdog_class:
    parser.error('--watchdog-files requires --watchdog-class')
if args.watchdog_class and args.pstore_check != 'split':
    parser.error('--watchdog-class requires --pstore-check split')
paired = args.pstore_check in ('pair', 'wrapped', 'split')
wrapped = args.pstore_check == 'wrapped'
split = args.pstore_check == 'split'
zone_bytes = 131072 if split else 4096 if wrapped else 0x100000
reserved_bytes = 589824 if split else zone_bytes
# ram.c divides the dump region among floor(dump_bytes / record_size) slots.
console_offset = reserved_bytes - 3 * zone_bytes if split else 0
if args.pstore_check and (not args.trim5 or not args.diagnostic_init or args.cache_el0):
    parser.error('--pstore-check requires --trim5 --diagnostic-init without --cache-el0')
if args.cache_el0 and not (args.trim5 and args.diagnostic_init):
    parser.error('--cache-el0 requires --trim5 --diagnostic-init')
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
    def build(dest, binary=source / 'busybox-arm64'):
        subprocess.run([sys.executable, out / 'build.py', '--busybox',
                        binary, '--out', dest], check=True,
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
    script = original.replace(old, new)
    if args.cache_el0 or args.pstore_check:
        anchor = 'log "USB2 peripheral RAM-only init reached: $(uname -r)"'
        if script.count(anchor) != 1:
            raise ValueError('unexpected init milestone')
        probe = '/cache-el0 || fail cache-el0'
        if args.pstore_check:
            probe = '''mount -t pstore pstore /sys/fs/pstore || fail pstore-mount
record=/sys/fs/pstore/console-ramoops-0
if [ -f "$record" ]; then
    digest=$(/bin/busybox sha256sum "$record") || fail pstore-read
    log "VM pstore sha256=${digest%% *}"
else
    log "VM pstore absent"
fi'''
        if args.six_cpus:
            import smp_fixture
            probe += smp_fixture.PROBE
            if args.vm_pty:
                mode = 'devpts' if args.devpts_busybox else 'legacy'
                outcome = 'uname-ok' if args.devpts_busybox else 'legacy-rejected'
                pty_marker = f'VM local PTY tty=3 release=ok exit=37 allocator={outcome}'
                probe += f'/vm-pty {mode} || fail vm-pty\nlog "{pty_marker}"\n'
        if args.watchdog_class:
            probe += '''
set -- /sys/class/watchdog/watchdog*
[ "$#" -eq 1 ] && [ -d "$1" ] || fail watchdog-count
target=$(readlink "$1") || fail watchdog-link
case "$target" in
    */devices/virtual/watchdog/watchdog0) ;;
    *) fail watchdog-target ;;
esac
for attr in device state identity timeout nowayout; do
    if [ -e "$1/$attr" ] || [ -L "$1/$attr" ]; then fail watchdog-attribute; fi
done
log "VM watchdog class=1 virtual=1 parent=0 attrs=0"'''
        if args.watchdog_files:
            import watchdog_fixture
            probe += watchdog_fixture.PROBE
            if args.metadata_busybox:
                import build_metadata_busybox as metadata
                binary = args.metadata_busybox.resolve() / 'work/busybox-arm64'
                if metadata.digest(binary) != '59f168ccd476f528ef47e156c9868b31b2e481db8c3c536888d5b52b40ca1886':
                    raise ValueError('unexpected metadata BusyBox')
                metadata_report = metadata.verify(binary)
                probe += watchdog_fixture.METADATA
        script = script.replace(anchor, anchor + '\n' + probe)
    (out / 'init').write_text(script)
    initrd = out / 'diagnostic.cpio.gz'
    if args.devpts_busybox:
        import build_metadata_busybox as metadata
        binary = args.devpts_busybox.resolve() / 'work/busybox-arm64'
        if metadata.digest(binary) != 'd7be02117ce15712d76845edbc75f96ddcb3dc1fbeeeecdb0541674d1377372e':
            raise ValueError('unexpected devpts BusyBox')
        devpts_report = metadata.verify(binary, devpts=True)
    build(initrd, binary if args.metadata_busybox or args.devpts_busybox else source / 'busybox-arm64')
    if args.vm_pty:
        subprocess.run(['aarch64-linux-gnu-gcc', '-static', '-Os', '-s', '-Wall', '-Wextra', '-Werror',
                        Path(__file__).with_name('vm-pty.c').resolve(), '-o', out / 'vm-pty', '-lutil'],
                       check=True, timeout=30)
        os.utime(out / 'vm-pty', (0, 0))
        overlay = subprocess.check_output(['cpio', '--quiet', '-o', '-H', 'newc',
                                           '--owner=0:0', '--reproducible'],
                                          cwd=out, input=b'vm-pty\n')
        combined = gzip.decompress(initrd.read_bytes()) + overlay
        initrd = out / 'vm-pty.cpio.gz'
        initrd.write_bytes(gzip.compress(combined, mtime=0))
    if args.watchdog_files:
        initrd, fixture_hashes = watchdog_fixture.package(out, initrd, bool(args.metadata_busybox))
    if args.cache_el0:
        sample = (repo / 'private-diagnostics/trim5-el0-build-01/sample').read_bytes()
        sample_hash = hashlib.sha256(sample).hexdigest()
        if sample_hash != '03ca55bb7c163ee382174d02e6430b20e6964ffa0dadd328b4eb2a73259308dc':
            raise ValueError('unexpected EL0 diagnostic')
        binary = out / 'cache-el0'
        binary.write_bytes(sample)
        binary.chmod(0o755)
        overlay = subprocess.check_output(['cpio', '--quiet', '-o', '-H', 'newc',
                                           '--owner=0:0', '--reproducible'],
                                          cwd=out, input=b'cache-el0\n')
        combined = gzip.decompress(initrd.read_bytes()) + overlay
        initrd = out / 'cache-el0.cpio.gz'
        initrd.write_bytes(gzip.compress(combined, mtime=0))

base = ['qemu-system-aarch64', '-nodefaults', '-nic', 'none', '-display', 'none',
        '-accel', 'tcg', '-cpu', 'max', '-m', '1G', '-smp', '6' if args.six_cpus else '2', '-no-reboot']
machine = 'virt,gic-version=3'
if args.vm_smc:
    machine += ',virtualization=on'
if args.cache_el0:
    machine += ',mte=' + args.cache_el0
dt = out / 'virt.dtb'
subprocess.run(base + ['-machine', machine + ',dumpdtb=virt.dtb'], cwd=out,
               check=True, timeout=15)
if args.six_cpus:
    conduit = subprocess.check_output(['fdtget', '-ts', dt, '/psci', 'method']).strip()
    if conduit != (b'smc' if args.vm_smc else b'hvc'):
        raise ValueError('unexpected virtual PSCI conduit')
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
        (reserved, 'ranges', []), (node, 'reg', ['0', '7f800000', '0', format(reserved_bytes, 'x')]),
        (node, 'console-size', [format(zone_bytes, 'x')])):
    subprocess.run(['fdtput', '-tx', dt, name, key, *values], check=True)
if split:
    for key in ('record-size', 'ftrace-size', 'pmsg-size'):
        subprocess.run(['fdtput', '-tx', dt, node, key, format(zone_bytes, 'x')], check=True)
subprocess.run(['fdtput', '-ts', dt, node, 'compatible', 'ramoops'], check=True)

def read_console(buf):
    """QEMU console only, no ECC. Reject partial logs except in the explicit ring test."""
    if len(buf) != zone_bytes:
        raise ValueError('truncated VM console zone')
    signature, start, size = struct.unpack_from('<III', buf)
    capacity = zone_bytes - 12
    if signature != 0x43474244 or not 0 < size <= capacity:
        raise ValueError('invalid VM console header')
    if wrapped:
        if size != capacity or not 0 < start < capacity:
            raise ValueError('expected a full ring with a nonzero wrap offset')
        return buf[12 + start:] + buf[12:12 + start]
    if size == capacity or start != size:
        raise ValueError('expected a complete linear console')
    return buf[12:12 + size]


def boot_vm(cmd, ram, prefix):
    with (out / (prefix + 'qemu.log')).open('xb') as log, subprocess.Popen(
            cmd, stdin=subprocess.DEVNULL, stdout=log, stderr=log) as proc:
        try:
            proc.wait(timeout=15)
            raise RuntimeError('VM exited early; inspect ' + prefix + 'qemu.log')
        except subprocess.TimeoutExpired:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                raise
    with ram.open('rb') as f:
        f.seek(0x7f800000 - 0x40000000 + console_offset)
        buf = f.read(zone_bytes)
    (out / (prefix + 'console.bin')).write_bytes(buf)
    console = read_console(buf)
    (out / (prefix + 'console.log')).write_bytes(console)
    if not 0 <= console.find(markers[0]) < console.find(markers[1]):
        raise RuntimeError('no ordered kernel and BusyBox milestones in VM console')
    if any(text in console for text in (b'Kernel panic', b'Internal error:', b'ECM ready')):
        raise RuntimeError('unexpected VM state')
    if args.watchdog_class:
        sequence = (b'softdog: initialized.', markers[0], markers[1], b'q3-ram: VM pstore ',
                    b'q3-ram: VM watchdog class=1 virtual=1 parent=0 attrs=0\n',
                    b'q3-ram: FAILED: DT-role')
        positions = [console.find(tag) for tag in sequence]
        if positions != sorted(positions) or any(console.count(tag) != 1 for tag in sequence):
            raise RuntimeError('unexpected watchdog class evidence')
    if args.watchdog_files:
        watchdog_fixture.verify(console, fixture_hashes, bool(args.metadata_busybox))
    if args.six_cpus:
        smp_fixture.verify(console)
        if args.vm_pty:
            token = f'q3-ram: {pty_marker}\n'.encode()
            if console.count(token) != 1 or not (console.find(b'VM CPU masks') < console.find(token)
                                                  < console.find(b'q3-ram: FAILED: DT-role')):
                raise ValueError('unexpected local PTY evidence')
    return buf, console


markers = [b'Run /init as init process', b'q3-ram: USB2 peripheral RAM-only init reached: ' +
           release.encode()]
with tempfile.TemporaryDirectory(dir='/tmp/opencode') as tmp:
    ram = Path(tmp) / 'virt-ram'
    if args.pstore_check == 'previous':
        previous = (repo / 'private-diagnostics/trim5-vm-el0-off-01/console.bin').read_bytes()
        if (len(previous) != 0x100000 or hashlib.sha256(previous).hexdigest() !=
                '4cd602435c3a026d12d25bf55e388a3994de0dc3f1897567aaf8f7c468568e9f'):
            raise ValueError('unexpected QEMU console fixture')
        with ram.open('xb') as backing:
            backing.truncate(1 << 30)
            backing.seek(0x7f800000 - 0x40000000)
            backing.write(previous)
    cmd = base + ['-machine', machine + ',memory-backend=ram', '-object',
                  f'memory-backend-file,id=ram,size=1G,mem-path={ram},share=on',
                  '-kernel', str(image), '-initrd', str(initrd), '-dtb', str(dt),
                  '-append', 'rdinit=/init loglevel=8 panic=-1']
    if paired:
        previous, first = boot_vm(cmd, ram, 'first-')
        if (first.count(b'q3-ram: VM pstore ') != 1 or not first.find(markers[1]) <
                first.find(b'q3-ram: VM pstore absent\n') < first.find(b'q3-ram: FAILED: DT-role')):
            raise RuntimeError('expected an empty first boot')
        identity = ram.stat()
    _, console = boot_vm(cmd, ram, '')
    if paired and not os.path.samestat(identity, ram.stat()):
        raise RuntimeError('changed VM backing')
diagnostic = args.diagnostic_init
if diagnostic and console.find(b'q3-ram: FAILED: DT-role') <= console.find(markers[1]):
    raise RuntimeError('missing explicit USB role failure in diagnostic VM log')
result = dict(platform='QEMU virt TCG', release=release, original_initrd=not diagnostic,
              image_sha256=image_hash,
              initrd_sha256=hashlib.sha256(initrd.read_bytes()).hexdigest(),
              explicit_dt_role_failure=b'q3-ram: FAILED: DT-role' in console,
              busybox_init_reached=True, vm_console_bytes=len(console), quest_boot_proven=False,
              usb_ecm_verified=False, quest_log_retention_verified=False)
if args.six_cpus:
    result.update(vm_cpu_count=6, vm_cpu_boots=2, vm_psci_method=conduit.decode(),
                  secondary_shutdown_proven=False, hardware_candidate=False)
    if args.vm_pty:
        result.update(local_pty_boots=2, usb_terminal_verified=False, allocator=outcome,
                      vm_pty_archive_bytes=initrd.stat().st_size)
        if args.devpts_busybox:
            result.update(devpts_busybox=devpts_report)
if args.pstore_check:
    expected = b'absent'
    if paired or args.pstore_check == 'previous':
        payload = read_console(previous)
        digest = hashlib.sha256(payload).hexdigest()
        if wrapped and payload == previous[12:]:
            raise RuntimeError('ring ordering indistinguishable from raw order')
        expected = b'sha256=' + digest.encode()
        result.update(previous_log_bytes=len(payload), previous_log_sha256=digest)
    prefix = b'q3-ram: VM pstore '
    if (console.count(prefix) != 1 or not console.find(markers[1]) <
            console.find(prefix + expected + b'\n') < console.find(b'q3-ram: FAILED: DT-role')):
        raise RuntimeError('guest pstore observation missing, ambiguous or incorrect')
    result.update(vm_pstore_fixture=args.pstore_check, guest_pstore_check_passed=True,
                  shared_vm_ram_pair=paired, console_zone_bytes=zone_bytes,
                  vm_reserved_bytes=reserved_bytes, vm_console_offset=console_offset,
                  retained_tail_only=wrapped, automatic_persistence_proven=False)
if args.watchdog_class:
    result.update(vm_virtual_watchdog_entries=1, vm_watchdog_observations=2,
                  quest_watchdog_identified=False)
if args.watchdog_files:
    result.update(fixture_hashes=fixture_hashes, fixture_readbacks=4,
                  initrd_bytes=initrd.stat().st_size, module_loading_tested=False,
                  hardware_candidate=False)
if args.metadata_busybox:
    result.update(metadata_busybox=metadata_report, metadata_boots=2)
if args.cache_el0:
    pattern = rb'schema=1 scope=el0 dmin_bytes=(\d+) cwg_bytes=(\d+) mte_hwcap=([01])\n'
    samples = list(re.finditer(pattern, console))
    if (len(samples) != 1 or console.count(b'scope=el0') != 1 or
            not console.find(markers[1]) < samples[0].start() < console.find(b'q3-ram: FAILED: DT-role')):
        raise RuntimeError('missing, duplicate or out-of-order EL0 result')
    dmin, cwg, mte = map(int, samples[0].groups())
    if mte != int(args.cache_el0 == 'on'):
        raise RuntimeError('unexpected virtual MTE capability')
    result.update(virtual_mte=args.cache_el0, sample_sha256=sample_hash,
                  dmin_bytes=dmin, cwg_bytes=cwg, mte_hwcap=mte)
if diagnostic:
    result.update(baseline_newc_identical=True, baseline_gzip_identical=(
        hashlib.sha256(baseline).hexdigest() ==
        '32dce3695e184dbea3738c0750d76ae211fe19b564cc23e83375cad04d19e34e'))
(out / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
