#!/usr/bin/env python3
"""Run the complete fake-ADB regression suite against the separate fixed policy."""
from pathlib import Path

here = Path(__file__).resolve().parent
original = here.parent / 'cma-small-allocation/test-runner.py'
text = original.read_text()
# Explicit fixture adaptations only. This never rewrites/executes device code.
replacements = {
    "here = Path(__file__).resolve().parent": "here = Path(__file__).resolve().parent",
    "spec.loader.exec_module(m)": "spec.loader.exec_module(m)\nm = m.load_engine()",
    "(here / 'dtb-anchor-review.json')": "(here.parent / 'cma-small-allocation/dtb-anchor-review.json')",
    'bytes=2097152 pages=512 align_order=9': 'bytes=32768000 pages=8000 align_order=9',
    "b'pages=512'": "b'pages=8000'",
    '/data/local/tmp/eris-cma-small-': '/data/local/tmp/eris-cma-imagefit-',
    'PASS small-CMA runner:': 'PASS imagefit runner:',
}
for before, after in replacements.items():
    assert before in text, before
    text = text.replace(before, after)
namespace = {'__file__': str(here / 'test-runner.py'), '__name__': '__main__'}
exec(compile(text, str(original) + ':imagefit-fixture', 'exec'), namespace)
engine = namespace['m']
token = namespace['TOKEN']
report = namespace['report'](token)
reject = namespace['rejected']
reject(engine.parse_report, report.replace(b'bytes=32768000 pages=8000',
                                         b'bytes=2097152 pages=512'), token)
reject(engine.parse_report, report.replace(b'bytes=32768000', b'bytes=33554432'), token)
assert namespace['all_steps'].count('insert-once') == 1
print('PASS imagefit policy: old 2 MiB / 32 MiB reports rejected; shared failure-freeze suite exercised')
