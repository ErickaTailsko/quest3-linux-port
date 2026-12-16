#!/usr/bin/env python3
"""One fixed diagnostic trial; strict extended report and callback-safe cleanup."""
import argparse
import importlib.util
from pathlib import Path
import re

REPO = Path(__file__).resolve().parents[2]
MODULE_HASH = '772149d8d9dde111700b47a596c40b35fa2d35cc1b9bc108db579c513c79c30a'
MODULE_BYTES = 323232
DTB_HASH = '6585b88443fb974d60956d5db9801bd47b203e2bb77f1ed23afb4dc563d5515a'
FIELDS = ('setup_error', 'detach_error', 'mask', 'drained', 'trace_pinned', 'bad',
          'events', 'phase', 'busy', 'finish_page', 'info_page', 'migrated',
          'reclaimed', 'mapped', 'isolate_fail', 'migrate_fail', 'test_fail')


def parse_diagnostic(data, attempt, core_parser):
    if not isinstance(data, bytes) or len(data) > 1024 or len(data.splitlines()) != 4:
        raise ValueError('diagnostic report size/line count')
    lines = data.splitlines(keepends=True)
    result = core_parser(b''.join(lines[:3]), attempt)
    signed = rb'(0|-[1-9][0-9]{0,3})'
    unsigned = rb'(0|[1-9][0-9]{0,19})'
    pattern = rb'diag_schema=1 ' + b' '.join(
        name.encode() + b'=' + (signed if name.endswith('error') else unsigned)
        for name in FIELDS) + rb'\n'
    match = re.fullmatch(pattern, lines[3])
    if not match:
        raise ValueError('noncanonical diagnostic extension')
    d = dict(zip(FIELDS, map(int, match.groups())))
    for name, value in d.items():
        if name.endswith('error'):
            if not -4095 <= value <= 0:
                raise ValueError('error out of range')
        elif not 0 <= value < (1 << (64 if name in ('migrated', 'reclaimed', 'mapped') else 32)):
            raise ValueError('counter overflow')
    if any(d[n] not in (0, 1) for n in ('drained', 'trace_pinned', 'bad', 'finish_page', 'info_page')):
        raise ValueError('nonboolean observer flag')
    if d['mask'] > 15 or d['events'] > 64 or d['phase'] > 3:
        raise ValueError('observer bound')
    if d['mask']:
        if not d['trace_pinned'] or d['drained'] or not d['detach_error']:
            raise ValueError('inconsistent residual callback registration')
    elif d['trace_pinned'] or not d['drained'] or d['detach_error']:
        raise ValueError('inconsistent detached/drained state')
    if d['setup_error'] and result['alloc_calls']:
        raise ValueError('allocation after observer setup error')
    if not result['alloc_calls'] and any(d[n] for n in (
            'events', 'phase', 'busy', 'finish_page', 'info_page', 'migrated',
            'reclaimed', 'mapped', 'isolate_fail', 'migrate_fail', 'test_fail')):
        raise ValueError('trace data without own allocation')
    complete = bool(result['alloc_calls'] and not d['bad'] and d['phase'] == 3)
    if complete:
        if (d['events'] != d['busy'] + 3 or
                d['finish_page'] != int(result['acquired']) or
                d['info_page'] != int(result['acquired'])):
            raise ValueError('trace lifecycle disagrees with direct result')
    stages = [stage for key, stage in (
        ('isolate_fail', 'isolation'), ('migrate_fail', 'migration'),
        ('test_fail', 'page-test')) if d[key]]
    if not complete:
        diagnosis = 'capture-incomplete'
    elif result['acquired']:
        diagnosis = 'acquired'
    elif stages:
        diagnosis = 'null-with-acr-failure-evidence'
    elif d['busy']:
        diagnosis = 'null-with-ebusy-candidate-evidence'
    else:
        diagnosis = 'null-zero-failure-counters'
    result.update(diagnostic=d, capture_complete=complete, diagnosis=diagnosis,
                  observed_failure_stages=stages,
                  cleanup_safe=result['cleanup_safe'] and not d['mask'] and bool(d['drained']))
    return result


def load_engine():
    spec = importlib.util.spec_from_file_location(
        'diagnostic_one_shot_engine', REPO / 'quest3/cma-small-allocation/runner.py')
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    engine.NAME = 'q3_cma_diag'
    engine.MODULE_HASH, engine.MODULE_BYTES = MODULE_HASH, MODULE_BYTES
    # Exact captured raw FDT; no wildcard, normalization or runtime hash option.
    engine.DTB_HASH = DTB_HASH
    engine.SYSFS = '/sys/kernel/q3_cma_diag'
    engine.REPORT_GEOMETRY = 'bytes=29360128 pages=7168 align_order=9'
    engine.REMOTE_PREFIX = '/data/local/tmp/eris-cma-diag-'
    engine.TRIAL_SCOPE = 'one instrumented 28 MiB allocation/immediate-release; no retry/payload'
    core = engine.parse_report
    engine.parse_report = lambda data, attempt: parse_diagnostic(data, attempt, core)
    return engine


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute-one-trial', action='store_true')
    parser.add_argument('--serial')
    parser.add_argument('--adb', default='/usr/bin/adb')
    args = parser.parse_args()
    if not args.execute_one_trial or not args.serial:
        parser.exit(2, 'No operation: one-trial consent flag and selected serial required.\n')
    engine = load_engine()
    engine.run(REPO / 'private-diagnostics/cma-diagnostic-live-01',
               REPO / 'private-diagnostics/cma-diagnostic-live-authorization-01.json',
               (REPO / '.work/cma-diagnostic-module-src-01/q3_cma_diag.ko').read_bytes(),
               engine.AdbTransport(args.adb, args.serial), consent=True)
