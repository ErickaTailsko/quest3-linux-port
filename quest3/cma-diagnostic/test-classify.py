#!/usr/bin/env python3
"""Synthetic causal-evidence negatives; never activates kernel tracing."""
from dataclasses import replace
import importlib.util
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('cma_diagnostic_classify', here / 'classify.py')
m = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = m
spec.loader.exec_module(m)
E, R = m.Event, m.Receipt
start = E('cma_alloc_start')
busy = E('cma_alloc_busy_retry')
finish = E('cma_alloc_finish')
info = E('cma_alloc_info')
base = R((start, finish, info), m.EXPECTED_REGISTRATIONS, True, True, False,
         False, 1, False, True)


def rejected(receipt):
    try:
        m.classify(receipt)
    except ValueError:
        return
    raise AssertionError('unsafe diagnostic accepted')


assert m.classify(base)['status'] == 'null-unresolved'
assert m.classify(replace(base, events=()))['status'] == 'no-standard-events-unknown'
for field, stage in (('nr_isolate_fail', 'isolation'),
                     ('nr_migrate_fail', 'migration'), ('nr_test_fail', 'page-test')):
    result = m.classify(replace(base, events=(start, finish, replace(info, **{field: 1}))))
    assert result['status'] == 'null-with-acr-failure-evidence'
    assert result['observed_failure_stages'] == [stage]
    assert result['acr_reached_evidence']
result = m.classify(replace(base, events=(start, busy, busy, finish, info)))
assert result['status'] == 'null-with-ebusy-candidate-evidence'
assert result['ebusy_candidate_events'] == 2
result = m.classify(replace(base, events=(start, finish, replace(info, nr_migrated=10))))
assert result['status'] == 'null-unresolved' and result['acr_reached_evidence']
# Earlier failure can coexist with eventual success; never label it final cause.
success = replace(base, direct_page_present=True, events=(
    start, busy, replace(finish, page_present=True),
    replace(info, page_present=True, nr_migrate_fail=1)))
assert m.classify(success)['status'] == 'acquired-after-observation'
for receipt in (base, success, replace(base, events=(start, busy, finish, info))):
    result = m.classify(receipt)
    for key in ('bitmap_exhaustion_proven', 'final_internal_errno_known',
                'maximum_capacity_proven', 'runtime_capture_implemented', 'boot_ready'):
        assert result[key] is False
for bad in (
        replace(base, detach_success=False), replace(base, srcu_rcu_drained=False),
        replace(base, overflow=True), replace(base, rejected_context_or_nested=True),
        replace(base, direct_report_valid=False), replace(base, direct_alloc_calls=2),
        replace(base, direct_alloc_calls=True), replace(base, registrations=frozenset()),
        replace(base, events=(finish, info)), replace(base, events=(start, info, finish)),
        replace(base, events=(start, start, finish, info)), replace(base, events=(start, finish)),
        replace(base, events=(start, finish, replace(info, page_present=True))),
        replace(base, events=(replace(start, count=8000), finish, info)),
        replace(base, events=(replace(start, align=8), finish, info)),
        replace(base, events=(replace(start, pool='dedicated'), finish, info)),
        replace(base, events=(start, finish, replace(info, nr_migrate_fail=-1))),
        replace(base, events=(start, finish, replace(info, nr_migrate_fail=1 << 32))),
        replace(base, events=(start, finish, replace(info, nr_migrated=True))),
        replace(base, events=(start, finish, replace(info, nr_mapped=1 << 64))),
        replace(base, events=(replace(start, nr_mapped=1), finish, info)),
        replace(base, events=(start,) + (busy,) * 62 + (finish, info)),
        replace(base, events=(), direct_page_present=True),
        replace(base, events=list(base.events))):
    rejected(bad)
print('PASS diagnostic host classifier: positive ACR-stage evidence, success after failure, zero-counter ambiguity, bounded sequence and lifetime negatives; no tracing or allocation')

spec = importlib.util.spec_from_file_location('cma_diagnostic_lifetime', here / 'lifetime.py')
life = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = life
spec.loader.exec_module(life)
names = tuple(sorted(m.EXPECTED_REGISTRATIONS))
state = life.State().step('pin')
for name in names:
    state = state.step('register:' + name)
state = state.step('activate').step('deactivate')
for name in reversed(names):
    state = state.step('detach:' + name)
try:
    state.step('unpin')
except ValueError:
    pass
else:
    raise AssertionError('unpin before grace period accepted')
assert state.step('drain').step('unpin').init_failure_allowed()
# Partial registration: error is not permission to return init failure while
# kernel retains a callback pointing into the module.
partial = life.State().step('pin').step('register:' + names[0])
partial = partial.step('register:' + names[1], ok=False)
assert not partial.init_failure_allowed()
frozen = partial.step('detach:' + names[0], ok=False)
assert frozen.pinned and frozen.registered and not frozen.init_failure_allowed()
for op in ('unpin', 'drain', 'detach:' + names[0]):
    try:
        frozen.step(op)
    except ValueError:
        pass
    else:
        raise AssertionError('recovery after detach failure accepted')
clean = partial.step('detach:' + names[0]).step('drain').step('unpin')
assert clean.init_failure_allowed()
assert life.State().step('pin').step('register:' + names[0], ok=False).step('unpin').init_failure_allowed()
print('PASS observer lifetime host model: pin before registration, partial setup, reverse detach, SRCU/RCU before unpin and residual-registration freeze')
