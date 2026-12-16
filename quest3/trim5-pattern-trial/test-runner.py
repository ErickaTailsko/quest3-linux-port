"""Pattern reports through the shared fake transport; never constructs real ADB."""
import json
from pathlib import Path
import re
import shlex
import subprocess
import tempfile
import runner

here = Path(__file__).resolve().parent
m = runner.configure(runner.JOINT['load_engine']())
anchor = json.loads((here.parent / 'cma-trim5fit/dtb-anchor-review.json').read_text())
assert anchor['current_raw_dtb_sha256'] == m.DTB_HASH  # synthetic engine only
record = json.loads((here / 'build-verification.json').read_text())
assert (m.MODULE_BYTES, m.MODULE_HASH) == (record['module_bytes'], record['module_sha256'])
for name, digest in record['source_sha256'].items():
    assert m.digest((here / name).read_bytes()) == digest
payload = b'host fixture only'
m.MODULE_HASH, m.MODULE_BYTES = m.digest(payload), len(payload)
BOOT = '12345678-1234-1234-1234-123456789abc'
OTHER_BOOT = '22345678-1234-1234-1234-123456789abc'
TOKEN = 'a' * 32


def report(attempt, outcome='pair-observed'):
    fields = {
        'pair-observed': (1, 0, 1, 4, 3, 0, 0),
        'identity-rejected': (0, -22, 0, 0, 0, 0, 0),
        'pin-rejected': (1, -19, 0, 5, 0, 0, 0),
        'allocation-null': (1, -12, 0, 5, 2, 0, 0),
        'invalid-range-released': (1, -34, 0, 5, 3, 0, 0),
        'release-failed-retained': (1, -16, 1, 6, 3, 1, 1),
    }[outcome]
    count = 6237 if fields[2] else 0
    keys = 'identity error pattern_ok phase peak held pinned'.split()
    return (f'schema=1 attempt={attempt} {runner.GEOMETRY}\n' +
            ' '.join(f'{k}={v}' for k, v in zip(keys, fields)) +
            f' elapsed_ns=10\nwritten={count} verified={count} cleared={count} zeros={count}\n'
            'payload_access=0 cache_publication_proven=0 dma_safety_proven=0 boot_ready=0\n').encode()


def rejected(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except (ValueError, RuntimeError, OSError):
        return
    raise AssertionError('unsafe acceptance')


good = report(TOKEN)
for field in (b'written=6237', b'verified=6237', b'cleared=6237', b'zeros=6237',
              b'pattern_pages=6237', b'held=0', b'boot_ready=0', b'payload_access=0'):
    rejected(m.parse_report, good.replace(field, field[:-1] + b'1'), TOKEN)
rejected(m.parse_report, good, 'b' * 32)
partial = report(TOKEN, 'release-failed-retained').replace(b'pattern_ok=1', b'pattern_ok=0')
partial = partial.replace(b'held=1', b'held=3').replace(b'error=-16', b'error=-5')
partial = partial.replace(b'verified=6237 cleared=6237 zeros=6237', b'verified=17 cleared=0 zeros=0')
assert not m.parse_report(partial, TOKEN)['cleanup_safe']
fixture = here.parent / 'cma-small-allocation/test-runner.py'
text = fixture.read_text()
text = text[text.index('class FakeAdb:'):].replace('eris-cma-small-', 'eris-pattern-')
exec(compile(text.replace('PASS small-CMA', 'PASS pattern'), str(fixture), 'exec'))
