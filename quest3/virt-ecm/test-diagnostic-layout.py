"""Reject a stale extent or truncated input even if the padded hashes agree."""
import hashlib

import diagnostic_layout
import readers
import views


def reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('inconsistent diagnostic accepted')


layout = diagnostic_layout.layout
assert layout(578382, 578382, 142)['zero_tail'] == 3250
reject(layout, 578382, 578382, 146)
reject(layout, 578382, 581632, 142)
reject(diagnostic_layout.checked_archive, bytes(578382), 'devpts')
marker = b'vm-overlap: verified=65536 advanced=6 minimum=4096\n'
first = b'vm-reader: cpu=0 '
assert readers.progress(marker + first, True) == 4096
assert readers.progress(first, False) == 0
reject(readers.progress, marker + first, False)
for bad in (first, first + marker, marker * 2 + first, marker.replace(b'4096', b'0') + first,
            marker.replace(b'4096', b'99999999') + first, marker.replace(b'advanced=6', b'advanced=5') + first,
            marker.replace(b'65536', b'65535') + first, b'vm-overlap: verified=65536 unfinished=6\n' + first):
    reject(readers.progress, bad, True)
print('PASS ECM transfer and reader progress receipts')
for args in [(785433, 595037, 192), (785433, 785433, 146), (785433, 786432, 192),
             (775010, 785433, 190), (775010, 775010, 192), (775010, 778240, 190),
             (0, 0, 0), (2097153, 2097153, 513)]:
    reject(layout, *args)
assert layout(2097152, 2097152, 512)['unused_initrd_pages'] == 0

data = b'example\0'
padded = data.ljust(4096, b'\0')
assert padded == data[:-1].ljust(4096, b'\0')
raw = hashlib.sha256(data).hexdigest()
rows = views.expected()
rows['initrd'] = hashlib.sha256(padded).hexdigest()
report = (f'vm-archive: bytes=8\nvm-archive: sha256={raw}\n' +
          ''.join(f'vm-view: {key} {value}\n' for key, value in rows.items())).encode()
assert views.verify(report, data) == rows
reject(views.verify, report, data[:-1])
reject(views.verify, report.replace(b'bytes=8', b'bytes=7'), data[:-1])
reject(views.verify, report.replace(b'bytes=8', b'bytes=9'), data)
reject(views.verify, report.replace(rows['initrd'].encode(), raw.encode()), data)
print('PASS exclusive size, stale page count, raw and zero-padded hashes')
