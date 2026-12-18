"""Compare two saved trim5 QEMU boots; never contact hardware."""
import hashlib
import json
from pathlib import Path
import struct
import sys


def inspect(folder, enabled):
    report = json.loads((folder / 'result.json').read_text())
    ram = (folder / 'console.bin').read_bytes()
    signature, start, size = struct.unpack_from('<III', ram)
    log = (folder / 'console.log').read_bytes()
    if (signature != 0x43474244 or start != size or not 0 < size < len(ram) - 12
            or log != ram[12:12 + size] or len(log) != report['vm_console_bytes']):
        raise ValueError('invalid VM ramoops record')
    feature = b'CPU features: detected: Memory Tagging Extension'
    init = b'q3-ram: USB2 peripheral RAM-only init reached: 5.10.246-gd7102a837402-q3-usb-trim5'
    sample = f'schema=1 scope=el0 dmin_bytes=64 cwg_bytes=64 mte_hwcap={int(enabled)}\n'.encode()
    failure = b'q3-ram: FAILED: DT-role'
    if (log.count(feature) != int(enabled) or log.find(feature) >= log.find(init)
            or log.count(b'scope=el0') != 1 or log.count(b'q3-ram: FAILED:') != 1
            or not 0 <= log.find(init) < log.find(sample) < log.find(failure)):
        raise ValueError('kernel and EL0 milestones disagree')
    if (report['virtual_mte'] != ('on' if enabled else 'off')
            or (report['dmin_bytes'], report['cwg_bytes'], report['mte_hwcap']) != (64, 64, int(enabled))
            or report['image_sha256'] != 'eb451e39efe78901cbb6074e3f7e9c676ce167d0642189bd423daf75ff6d786f'
            or report['sample_sha256'] != '03ca55bb7c163ee382174d02e6430b20e6964ffa0dadd328b4eb2a73259308dc'):
        raise ValueError('unexpected VM profile')
    archive = (folder / 'cache-el0.cpio.gz').read_bytes()
    if hashlib.sha256(archive).hexdigest() != report['initrd_sha256']:
        raise ValueError('changed VM initramfs')
    return archive


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('usage: compare-el0.py OFF_DIR ON_DIR')
    if inspect(Path(sys.argv[1]), False) != inspect(Path(sys.argv[2]), True):
        raise SystemExit('different VM initramfs images')
    print('PASS QEMU trim5: same initramfs, kernel and EL0 MTE agree, DminLine/CWG both 64')
