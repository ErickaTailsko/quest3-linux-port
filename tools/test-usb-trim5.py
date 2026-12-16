#!/usr/bin/env python3
"""Synthetic trim5 boundary, wrong Image identity and unexpected config changes."""
import importlib.util
from pathlib import Path
import struct
import tempfile

spec = importlib.util.spec_from_file_location('trim5', Path(__file__).with_name('verify-usb-trim5.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
t = m.trim4
release = b'5.10.246-gd7102a837402-q3-usb-trim5'
cfg = (t.REPO / 'quest3/configs/usb-trim4.config').read_bytes().replace(
    b'CONFIG_IKHEADERS=y\n', b'# CONFIG_IKHEADERS is not set\n')
image = bytearray(4096)
image[56:60] = b'ARM\x64'
image[64:64 + len(release)] = release
struct.pack_into('<QQQ', image, 8, 0, 24 << 20, 10)
elf = bytearray(64)
elf[:6] = b'\x7fELF\x02\x01'
struct.pack_into('<H', elf, 18, 183)
symbols = b'1 T qmp_get\n2 T qmp_send\n3 d qmp_mbox_driver\n'
files = {
    '.config': cfg, 'include/config/kernel.release': release + b'\n',
    'modules.builtin': ''.join('kernel/' + d + '.ko\n' for d in t.base.DRIVERS).encode(),
    'System.map': symbols, 'vmlinux.symvers': b'0x12345678 qmp_send vmlinux EXPORT_SYMBOL\n',
    'vmlinux': elf, 'arch/arm64/boot/Image': image,
}
for path in t.COMMANDS:
    files[path] = ('cmd := clang ' + ' '.join(t.FLAGS) + '\n').encode()
with tempfile.TemporaryDirectory(dir='/tmp/opencode') as tmp:
    out = Path(tmp)
    for name, data in files.items():
        (out / name).parent.mkdir(exist_ok=True, parents=True)
        (out / name).write_bytes(data)
    report = m.verify(out)
    assert report['request_pages'] == 6144 and not report['destination_ram_owned']
    assert report['nominal_aligned_starts_in_empty_32MiB_pool'] == 5
    oversized = image.copy()
    struct.pack_into('<Q', oversized, 16, (24 << 20) + 1)
    for name, data in (
            ('.config', cfg.replace(b'CONFIG_CFI_CLANG=y', b'CONFIG_CFI_CLANG=n')),
            ('.config', cfg.replace(b'# CONFIG_IKHEADERS is not set', b'CONFIG_IKHEADERS=y')),
            ('arch/arm64/boot/Image', oversized),
            ('arch/arm64/boot/Image', image.replace(release, b'wrong')),
            ('System.map', symbols + b'4 R kernel_headers_data\n'),
            (t.COMMANDS[-1], files[t.COMMANDS[-1]].replace(b'-flto', b'-flto=thin'))):
        (out / name).write_bytes(data)
        try:
            m.verify(out)
        except ValueError:
            pass
        else:
            raise AssertionError('unexpected artifact accepted: ' + name)
        (out / name).write_bytes(files[name])
print('PASS trim5: exact delta, 24 MiB ceiling, release, headers and provider protection checks')
