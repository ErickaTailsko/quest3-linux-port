#!/usr/bin/env python3
"""Offline classifier for FUTURE sanitized, single-call trace evidence.

No transport, kernel module, tracing registration or allocator operation.
Flags describe observed failures, never an inferred bitmap or final errno.
"""
from dataclasses import dataclass

NAMES = ('cma_alloc_start', 'cma_alloc_busy_retry', 'cma_alloc_finish', 'cma_alloc_info')
EXPECTED_REGISTRATIONS = frozenset(NAMES)
LIMIT = 64
COUNTERS = ('nr_migrated', 'nr_reclaimed', 'nr_mapped',
            'nr_isolate_fail', 'nr_migrate_fail', 'nr_test_fail')


@dataclass(frozen=True)
class Event:
    name: str
    count: int = 7168
    align: int = 9
    pool: str = 'linux,cma'
    page_present: bool = False
    nr_migrated: int = 0
    nr_reclaimed: int = 0
    nr_mapped: int = 0
    nr_isolate_fail: int = 0
    nr_migrate_fail: int = 0
    nr_test_fail: int = 0


@dataclass(frozen=True)
class Receipt:
    events: tuple
    registrations: frozenset
    detach_success: bool
    srcu_rcu_drained: bool
    overflow: bool
    rejected_context_or_nested: bool
    direct_alloc_calls: int
    direct_page_present: bool
    direct_report_valid: bool


def classify(receipt):
    if type(receipt) is not Receipt:
        raise ValueError('typed diagnostic receipt required')
    for name in ('detach_success', 'srcu_rcu_drained', 'overflow',
                 'rejected_context_or_nested', 'direct_page_present', 'direct_report_valid'):
        if type(getattr(receipt, name)) is not bool:
            raise ValueError('noncanonical receipt flag')
    if type(receipt.events) is not tuple or len(receipt.events) > LIMIT:
        raise ValueError('bounded immutable event sequence required')
    if (type(receipt.registrations) is not frozenset or
            receipt.registrations != EXPECTED_REGISTRATIONS):
        raise ValueError('exact observer registration set required')
    if type(receipt.direct_alloc_calls) is not int or receipt.direct_alloc_calls != 1:
        raise ValueError('one direct allocation report required')
    if not receipt.detach_success or not receipt.srcu_rcu_drained:
        raise ValueError('callback lifetime not closed; no classification')
    if receipt.overflow or receipt.rejected_context_or_nested or not receipt.direct_report_valid:
        raise ValueError('incomplete/ambiguous capture')
    for event in receipt.events:
        if type(event) is not Event or event.name not in NAMES:
            raise ValueError('foreign event')
        if (type(event.count) is not int or event.count != 7168 or
                type(event.align) is not int or event.align != 9 or event.pool != 'linux,cma'):
            raise ValueError('foreign request geometry/pool')
        if type(event.page_present) is not bool:
            raise ValueError('noncanonical page-presence flag')
        for name in COUNTERS:
            value = getattr(event, name)
            bits = 64 if name in ('nr_migrated', 'nr_reclaimed', 'nr_mapped') else 32
            upper = (1 << bits) - 1
            if type(value) is not int or not 0 <= value <= upper:
                raise ValueError('counter type/range')
        if event.name != 'cma_alloc_info' and any(getattr(event, n) for n in COUNTERS):
            raise ValueError('counters belong only to info')
        if event.name in ('cma_alloc_start', 'cma_alloc_busy_retry') and event.page_present:
            raise ValueError('start/busy event with acquired page')
    # Standard CMA tracepoints are skipped at some early returns. Even with
    # valid registration/drain, no events does NOT establish which early exit.
    if not receipt.events:
        if receipt.direct_page_present:
            raise ValueError('successful return without required standard events')
        return _result('no-standard-events-unknown', (), 0, False, False)
    sequence = [e.name for e in receipt.events]
    if (sequence[0] != 'cma_alloc_start' or len(sequence) < 3 or
            sequence[-2:] != ['cma_alloc_finish', 'cma_alloc_info'] or
            any(n != 'cma_alloc_busy_retry' for n in sequence[1:-2])):
        raise ValueError('missing/duplicate/out-of-order lifecycle events')
    finish, info = receipt.events[-2:]
    if finish.page_present != info.page_present or info.page_present != receipt.direct_page_present:
        raise ValueError('trace/direct return disagree')
    failures = tuple(label for field, label in (
        ('nr_isolate_fail', 'isolation'),
        ('nr_migrate_fail', 'migration'),
        ('nr_test_fail', 'page-test')) if getattr(info, field))
    busy = len(sequence) - 3
    acr_observed = bool(busy or failures or info.nr_migrated or info.nr_reclaimed or info.nr_mapped)
    if receipt.direct_page_present:
        acr_observed = True
    if receipt.direct_page_present:
        status = 'acquired-after-observation'
    elif failures:
        status = 'null-with-acr-failure-evidence'
    elif busy:
        status = 'null-with-ebusy-candidate-evidence'
    else:
        status = 'null-unresolved'
    return _result(status, failures, busy, acr_observed, receipt.direct_page_present)


def _result(status, failures, busy, acr_observed, acquired):
    return dict(status=status, observed_failure_stages=list(failures),
                ebusy_candidate_events=busy, acr_reached_evidence=acr_observed,
                acquired=acquired, bitmap_exhaustion_proven=False,
                final_internal_errno_known=False, maximum_capacity_proven=False,
                runtime_capture_implemented=False, boot_ready=False)
