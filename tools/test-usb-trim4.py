#!/usr/bin/env python3
"""Synthetic trim4 artifacts and negative policies; no build, device or boot."""
import importlib.util
from pathlib import Path
import struct
import tempfile

spec = importlib.util.spec_from_file_location('trim4', Path(__file__).with_name('verify-usb-trim4.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def rejected(fn, *args):
    try:
        fn(*args)
    except (ValueError, OSError, IndexError):
        return
    raise AssertionError('unsafe artifact/policy accepted')


baseline = (m.REPO / 'quest3/configs/usb-trim3.config').read_text()
config = baseline.replace('CONFIG_CC_OPTIMIZE_FOR_PERFORMANCE=y',
                          '# CONFIG_CC_OPTIMIZE_FOR_PERFORMANCE is not set').replace(
                              '# CONFIG_CC_OPTIMIZE_FOR_SIZE is not set',
                              'CONFIG_CC_OPTIMIZE_FOR_SIZE=y')
assert m.check_delta(baseline, config) == m.ALLOWED_DELTA
rejected(m.check_delta, baseline, baseline)
for key in ('CONFIG_ARM64_PTR_AUTH', 'CONFIG_ARM64_BTI_KERNEL',
            'CONFIG_SHADOW_CALL_STACK', 'CONFIG_CFI_CLANG', 'CONFIG_MODVERSIONS',
            'CONFIG_LTO_CLANG_FULL', 'CONFIG_PSTORE_PMSG', 'CONFIG_USB_CONFIGFS_ECM'):
    rejected(m.check_delta, baseline, config.replace(key + '=y', '# ' + key + ' is not set'))
rejected(m.check_delta, baseline, config + '\nCONFIG_FOO=y\n')
rejected(m.check_delta, baseline, config + '\nCONFIG_CFI_CLANG=y\n')
rejected(m.check_delta, baseline, config.replace('CONFIG_ARM64_PTR_AUTH=y\n', ''))
command = 'cmd_test := clang ' + ' '.join(sorted(m.FLAGS)) + '\n'
m.check_command(command)
m.check_command(command.strip() + ' ' + ' '.join(sorted(m.CFI_MODE_FLAGS)))
for flag in m.FLAGS:
    rejected(m.check_command, command.replace(flag, ''))
for flag in ('-O2', '-Oz', '-Ofast', '-flto=thin', '-fno-lto', '-fno-sanitize=cfi',
             '-mbranch-protection=none', '-fno-stack-protector',
             '-fno-sanitize=cfi', '-fno-sanitize=all', '-fno-sanitize-blacklist=other',
             '-fsanitize-trap=all', '-fsanitize-recover=all'):
    rejected(m.check_command, command.strip() + ' ' + flag)
root = m.REPO / 'private-diagnostics/host-test-tmp'
root.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(prefix='trim4-artifacts-', dir=root) as temporary:
    p = Path(temporary)
    files = {
        '.config': config.encode(),
        'include/config/kernel.release': b'5.10.246-gd7102a837402-q3-usb-trim4-size\n',
        'modules.builtin': ''.join('kernel/' + d + '.ko\n' for d in m.base.DRIVERS).encode(),
        'System.map': b'1 T qmp_get\n2 T qmp_send\n3 d qmp_mbox_driver\n',
        'vmlinux.symvers': b'0x12345678 qmp_send vmlinux EXPORT_SYMBOL\n',
    }
    elf = bytearray(64)
    elf[:6] = b'\x7fELF\x02\x01'
    struct.pack_into('<H', elf, 18, 183)
    files['vmlinux'] = elf
    image = bytearray(4096)
    image[56:60] = b'ARM\x64'
    struct.pack_into('<QQQ', image, 8, 0, 24 * 1024 * 1024, 0xa)
    files['arch/arm64/boot/Image'] = image
    files.update({path: command.encode() for path in m.COMMANDS})
    for name, data in files.items():
        path = p / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    result = m.verify(p)
    assert result['artifact_checks_passed'] and result['profile'] == 'usb-trim4'
    for key in ('boot_ready', 'boot_tested', 'destination_ram_owned', 'performance_validated',
                'capacity_inferred_from_size', 'subsystems_removed'):
        assert result[key] is False
    for name, bad in (
            ('.config', baseline.encode()),
            ('include/config/kernel.release', b'5.10.246-gd7102a837402-q3-usb-trim3\n'),
            ('drivers/usb/gadget/function/.f_ecm.o.cmd', command.replace('-Os', '-O2').encode()),
            ('System.map', files['System.map'] + b'4 R __start_BTF\n')):
        path = p / name
        path.write_bytes(bad)
        rejected(m.verify, p)
        path.write_bytes(files[name])
    struct.pack_into('<Q', image, 16, 32 * 1024 * 1024 + 1)
    (p / 'arch/arm64/boot/Image').write_bytes(image)
    rejected(m.verify, p)
print('PASS trim4: exact size-only config delta, protection/optimization negatives and synthetic artifacts; no capacity/boot claim')

# Regression for measured trim4 geometry, not a runtime allocation claim.
size = 28049408
alignment = 2 * 1024 * 1024
request = (size + alignment - 1) // alignment * alignment
assert size / (1024 * 1024) == 26.75
assert request == 28 * 1024 * 1024
assert 32768000 - size == 4718592
assert (32 * 1024 * 1024 - request) // alignment + 1 == 3
assert request + 2 * alignment == 32 * 1024 * 1024
