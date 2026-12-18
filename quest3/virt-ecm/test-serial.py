"""Offline rejection controls for the VM serial evidence parser."""
import hashlib

import receipt
import run


release = run.RELEASE.encode()
sample = (b'Linux version ' + release + b'\nRun /init as init process\n'
          b'q3-ram: USB2 peripheral RAM-only init reached: ' + release +
          b'\nvm-ecm: peer=usb1 driver=cdc_ether speed=high-speed\n'
          b'vm-ecm: transferred=8192\nvm-ecm: transferred=8192\n'
          b'vm-ecm: sha256=' + b'1' * 64 + b' tx=12 rx=9\nvm-ecm: PASS\n')
report = run.verify(sample)
assert report['log_bytes'] == 8192 and not report['physical_usb_verified']
for broken in (sample.replace(b'8192', b'8191', 1), sample.replace(b'rx=9', b'rx=0'),
               sample.replace(b'cdc_ether', b'other'), sample.replace(b'Linux version', b''),
               sample.replace(b'1' * 64, b'1' * 63), sample[:-1], b'Kernel panic\n' + sample,
               sample + sample, sample.replace(b'8192', b'1048577')):
    try:
        run.verify(broken)
    except ValueError:
        continue
    raise AssertionError('invalid serial evidence accepted')
print('PASS virtual ECM serial evidence rejection controls')

payload = b'Linux version ' + release + b'\ncdc_ether\n' + bytes(range(256)) * 17
meta = dict(log_bytes=len(payload), log_sha256=hashlib.sha256(payload).hexdigest())
lines = [f'vm-rx:{pos:08x}:{payload[pos:pos+64].hex()}\n'.encode()
         for pos in range(0, len(payload), 64)]
assert receipt.decode(b''.join(lines), meta, run.RELEASE) == payload
for invalid in (lines[:-1], lines[:1] + lines, lines[1:], lines[::-1],
                [lines[0].replace(b'4c69', b'4c68')] + lines[1:]):
    try:
        receipt.decode(b''.join(invalid), meta, run.RELEASE)
    except ValueError:
        continue
    raise AssertionError('damaged serial payload accepted')
