#!/usr/bin/env python3
"""Full fake-ADB suite under diagnostic policy, plus callback residual negatives."""
from pathlib import Path

here = Path(__file__).resolve().parent
original = here.parent / 'cma-small-allocation/test-runner.py'
text = original.read_text()
replacements = {
    "spec.loader.exec_module(m)": "spec.loader.exec_module(m)\nm = m.load_engine()",
    "(here / 'dtb-anchor-review.json')": "(here / 'dtb-anchor-review.json')",
    'bytes=2097152 pages=512 align_order=9': 'bytes=29360128 pages=7168 align_order=9',
    "b'pages=512'": "b'pages=7168'",
    '/data/local/tmp/eris-cma-small-': '/data/local/tmp/eris-cma-diag-',
    'PASS small-CMA runner:': 'PASS diagnostic runner:',
    '    return text.encode()': '''    page = values['acquired']
    traced = values['alloc_calls']
    text += ('diag_schema=1 setup_error=0 detach_error=0 mask=0 drained=1 trace_pinned=0 bad=0 '
             f'events={3 if traced else 0} phase={3 if traced else 0} busy=0 '
             f'finish_page={page} info_page={page} migrated=0 reclaimed=0 mapped=0 '
             'isolate_fail=0 migrate_fail=0 test_fail=0\\n')
    return text.encode()''',
}
for before, after in replacements.items():
    assert before in text, before
    text = text.replace(before, after)
namespace = {'__file__': str(here / 'test-runner.py'), '__name__': '__main__'}
exec(compile(text, str(original) + ':diagnostic-fixture', 'exec'), namespace)
m, token, report, rejected = (namespace[n] for n in ('m', 'TOKEN', 'report', 'rejected'))
good = report(token, 'allocation-null')
parsed = m.parse_report(good, token)
assert parsed['capture_complete'] and parsed['diagnosis'] == 'null-zero-failure-counters'
assert m.parse_report(good.replace(b'migrate_fail=0', b'migrate_fail=1'), token)['observed_failure_stages'] == ['migration']
residual = good.replace(b'detach_error=0 mask=0 drained=1 trace_pinned=0',
                        b'detach_error=-5 mask=1 drained=0 trace_pinned=1')
assert not m.parse_report(residual, token)['cleanup_safe']
for bad in (
        good.replace(b'mask=0', b'mask=1'),
        good.replace(b'drained=1', b'drained=0'),
        good.replace(b'events=3', b'events=65'),
        good.replace(b'info_page=0', b'info_page=1'),
        good.replace(b'trace_pinned=0', b'trace_pinned=1'),
        good.replace(b'setup_error=0', b'setup_error=-12'),
        good.replace(b'migrate_fail=0', b'migrate_fail=4294967296'),
        good.replace(b'migrated=0', b'migrated=18446744073709551616'),
        good.replace(b'phase=3', b'phase=4')):
    rejected(m.parse_report, bad, token)

class ResidualCallbacks(namespace['FakeAdb']):
    def remote(self, command, token, data, label):
        result = super().remote(command, token, data, label)
        if label == 'read-report':
            result.stdout = result.stdout.replace(
                b'detach_error=0 mask=0 drained=1 trace_pinned=0',
                b'detach_error=-5 mask=1 drained=0 trace_pinned=1')
        return result

# Original suite's temporary root has closed; use a fresh host-only directory.
import tempfile
with tempfile.TemporaryDirectory(dir=here.parents[1] / 'private-diagnostics/host-test-tmp') as temporary:
    p = Path(temporary)
    fake = ResidualCallbacks(outcome='allocation-null')
    rejected(m.run, p / 'out', p / 'guard.json', namespace['payload'], fake, consent=True)
    assert fake.calls[-1] == 'read-report' and fake.loaded and not fake.unloads
print('PASS diagnostic extension: strict observer bounds, trace/result coherence and freeze without unload on residual callbacks')
