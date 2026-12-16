#!/usr/bin/env python3
"""Exercise the 24 MiB policy using fake transport only."""
import json
from pathlib import Path

here = Path(__file__).resolve().parent
original = here.parent / 'cma-imagefit/test-runner.py'
text = original.read_text()
for before, after in (
        ('32768000', '25165824'), ('8000', '6144'),
        ("here.parent / 'cma-small-allocation/dtb-anchor-review.json'",
         "here / 'dtb-anchor-review.json'"),
        ('eris-cma-imagefit-', 'eris-cma-trim5fit-'),
        ('PASS imagefit', 'PASS trim5fit')):
    assert before in text, before
    text = text.replace(before, after)
namespace = {'__file__': str(here / 'test-runner.py'), '__name__': '__main__'}
exec(compile(text, str(original) + ':trim5fit-fixture', 'exec'), namespace)
engine = namespace['engine']
report = namespace['report']
token = namespace['token']
reject = namespace['reject']
for old in (b'bytes=32768000 pages=8000', b'bytes=29360128 pages=7168'):
    reject(engine.parse_report, report.replace(b'bytes=25165824 pages=6144', old), token)
image = json.loads((here.parent / 'usb-trim/trim5-verification.json').read_text())
assert image['rounded_request_bytes'] == 25165824 and image['request_pages'] == 6144
assert 22 * 2**20 < int(image['image_size'], 16) <= 24 * 2**20
print('PASS trim5fit policy: previous 28 and 31.25 MiB reports rejected')
