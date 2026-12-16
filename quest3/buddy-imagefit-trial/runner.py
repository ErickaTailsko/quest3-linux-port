#!/usr/bin/env python3
"""Fixed seven-block trial, exact artifact/DT, one-shot foreground transport."""
import argparse
import importlib.util
from pathlib import Path
import re

REPO = Path(__file__).resolve().parents[2]
MODULE_HASH = '7464c6a8ea4f53bfbcef6c44ba7f8403a20058fd8435cd458b7650dcf31d4d31'
MODULE_BYTES = 394016
DTB_HASH = '521dfc227194c204caa2838349f92d653c064bce9aeea7c8e509aec3064d87d8'
GEOMETRY = 'bytes=29360128 blocks=7 block_order=10'


def parse_report(data, attempt):
    if not re.fullmatch(r'[0-9a-f]{32}', attempt):
        raise ValueError('invalid attempt')
    if not isinstance(data, bytes) or len(data) > 1024:
        raise ValueError('report type/size')
    pattern = (
        rb'schema=1 attempt=' + attempt.encode() + b' ' + GEOMETRY.encode() + rb'\n'
        rb'attempted=([01]) error=(0|-[1-9][0-9]{0,2}) contiguous=([01]) '
        rb'released=([01]) phase=([0-4]) held_blocks=([0-7]) pinned=([01]) '
        rb'elapsed_ns=(0|[1-9][0-9]{0,19})\n'
        rb'payload_access=0 hard_deadline_proven=0 dma_safety_proven=0 '
        rb'cache_publication_proven=0 boot_ready=0\n')
    match = re.fullmatch(pattern, data)
    if not match:
        raise ValueError('foreign/noncanonical report')
    attempted, error, fit, released, phase, held, pinned, ns = map(int, match.groups())
    if ns >= 1 << 64:
        raise ValueError('duration overflow')
    if (attempted, error, fit, released, phase, held, pinned) == (1, 0, 1, 1, 2, 0, 0):
        outcome = 'pair-observed'
    elif (attempted == 1 and error in (-12, -19, -28, -34) and
          (fit, released, phase, held, pinned) == (0, 0, 3, 0, 0)):
        outcome = {-12: 'allocation-refused', -19: 'pin-refused',
                   -28: 'noncontiguous-released', -34: 'geometry-released'}[error]
    elif (attempted == 1 and error == -16 and not released and
          phase == 4 and pinned and (held == 7 if fit else held >= 2)):
        outcome = 'uncertain-retained'
    else:
        raise ValueError('inconsistent or unreviewed lifecycle result')
    return dict(outcome=outcome, attempted=bool(attempted), error=error,
                contiguous=bool(fit), released=bool(released), phase=phase,
                held_blocks=held, pinned=bool(pinned), elapsed_ns=ns,
                cleanup_safe=not held and not pinned,
                capacity_32mib_proven=False, boot_ready=False)


def load_engine():
    # Private module namespace: reuse only the reviewed foreground transaction.
    spec = importlib.util.spec_from_file_location(
        'buddy_trial_transport_engine', REPO / 'quest3/cma-small-allocation/runner.py')
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    engine.NAME = 'q3_buddy_trial'
    engine.MODULE_HASH = MODULE_HASH
    engine.MODULE_BYTES = MODULE_BYTES
    engine.DTB_HASH = DTB_HASH
    engine.SYSFS = '/sys/kernel/q3_buddy_trial'
    engine.REPORT_GEOMETRY = GEOMETRY
    engine.REMOTE_PREFIX = '/data/local/tmp/eris-buddy-trial-'
    engine.TRIAL_SCOPE = (
        'one transaction, at most seven 4 MiB/order10 allocations, immediate own-block '
        'release; no retry, retention for payload, staging, driver shutdown or handoff')
    engine.parse_report = parse_report
    return engine


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute-seven-block-trial', action='store_true')
    parser.add_argument('--serial')
    parser.add_argument('--adb', default='/usr/bin/adb')
    args = parser.parse_args()
    if not args.execute_seven_block_trial or not args.serial:
        parser.exit(2, 'No operation: explicit seven-block trial flag and serial required.\n')
    engine = load_engine()
    engine.run(REPO / 'private-diagnostics/buddy-imagefit-live-01',
               REPO / 'private-diagnostics/buddy-imagefit-live-authorization-01.json',
               (REPO / '.work/buddy-imagefit-trial-module-src-01/q3_buddy_trial.ko').read_bytes(),
               engine.AdbTransport(args.adb, args.serial), consent=True)
