#!/usr/bin/env python3
"""Run the full fake-ADB/freeze suite under the fixed 28 MiB policy."""
from pathlib import Path

here = Path(__file__).resolve().parent
original = here.parent / 'cma-imagefit/test-runner.py'
text = original.read_text()
for before, after in (
        ('32768000', '29360128'), ('8000', '7168'),
        ('eris-cma-imagefit-', 'eris-cma-trim4fit-'),
        ('PASS imagefit', 'PASS trim4fit')):
    assert before in text, before
    text = text.replace(before, after)
namespace = {'__file__': str(here / 'test-runner.py'), '__name__': '__main__'}
exec(compile(text, str(original) + ':trim4fit-fixture', 'exec'), namespace)
engine = namespace['engine']
report = namespace['report']
token = namespace['token']
reject = namespace['reject']
reject(engine.parse_report, report.replace(b'bytes=29360128 pages=7168',
                                         b'bytes=32768000 pages=8000'), token)
print('PASS trim4fit policy: previous 31.25 MiB report rejected too')
