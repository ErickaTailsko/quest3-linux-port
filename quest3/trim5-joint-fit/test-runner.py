"""Exercise the joint report and the existing fake transport, never ADB."""
import json
from pathlib import Path
import re
import shlex
import subprocess
import tempfile
import runner

here = Path(__file__).resolve().parent
m = runner.load_engine()
anchor = json.loads((here.parent / 'cma-trim5fit/dtb-anchor-review.json').read_text())
assert m.DTB_HASH == anchor['current_raw_dtb_sha256']
record = json.loads((here / 'build-verification.json').read_text())
assert record['module_sha256'] == m.MODULE_HASH and record['module_bytes'] == m.MODULE_BYTES
for filename, digest in record['source_sha256'].items():
    path = here.parent / 'layout-review' if filename == 'returned-layout-core.h' else here
    assert m.digest((path / filename).read_bytes()) == digest
payload = b'host fixture only'
m.MODULE_HASH, m.MODULE_BYTES = m.digest(payload), len(payload)
BOOT = '12345678-1234-1234-1234-123456789abc'
OTHER_BOOT = '22345678-1234-1234-1234-123456789abc'
TOKEN = 'a' * 32


def report(attempt, outcome='pair-observed'):
    values = {
        'pair-observed': (1, 0, 1, 4, 3, 0, 0),
        'identity-rejected': (0, -22, 0, 0, 0, 0, 0),
        'pin-rejected': (1, -19, 0, 5, 0, 0, 0),
        'allocation-null': (1, -12, 0, 5, 2, 0, 0),
        'invalid-range-released': (1, -34, 0, 5, 3, 0, 0),
        'release-failed-retained': (1, -16, 1, 6, 3, 1, 1),
    }[outcome]
    fields = 'identity error fit phase peak held pinned'.split()
    return (f'schema=1 attempt={attempt} {runner.GEOMETRY}\n' +
            ' '.join(f'{k}={v}' for k, v in zip(fields, values)) +
            ' elapsed_ns=10\npayload_access=0 dma_safety_proven=0 '
            'cache_publication_proven=0 boot_ready=0\n').encode()


def rejected(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except (ValueError, RuntimeError, OSError):
        return
    raise AssertionError('unsafe acceptance')


good = report(TOKEN)
for field in (b'peak=3', b'phase=4', b'held=0', b'pinned=0', b'boot_ready=0',
              b'fit=1', b'image_pages=6144', b'buddy_count=2', b'identity=1'):
    rejected(m.parse_report, good.replace(field, field[:-1] + b'2' if field[-1:] != b'2' else b'buddy_count=3'), TOKEN)
rejected(m.parse_report, good, 'b' * 32)
for peak in range(3):
    refused = report(TOKEN, 'allocation-null').replace(b'peak=2', f'peak={peak}'.encode())
    assert m.parse_report(refused, TOKEN)['cleanup_safe']
fixture = here.parent / 'cma-small-allocation/test-runner.py'
text = fixture.read_text()
text = text[text.index('class FakeAdb:'):].replace('eris-cma-small-', 'eris-joint-')
exec(compile(text.replace('PASS small-CMA', 'PASS joint'), str(fixture), 'exec'))
