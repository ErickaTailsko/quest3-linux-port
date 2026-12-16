#!/usr/bin/env python3
"""Single fixed 28 MiB trial; exact artifact and shared one-shot transport."""
import argparse
import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MODULE_HASH = '1733ecd93dc4e27e211f83569a6729585e5a266c6ea1c181904d32d69a37d22f'
MODULE_BYTES = 290896


def load_engine():
    spec = importlib.util.spec_from_file_location(
        'trim4fit_one_shot_engine', REPO / 'quest3/cma-small-allocation/runner.py')
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    engine.NAME = 'q3_cma_trim4fit'
    engine.MODULE_HASH = MODULE_HASH
    engine.MODULE_BYTES = MODULE_BYTES
    engine.SYSFS = '/sys/kernel/q3_cma_trim4fit'
    engine.REPORT_GEOMETRY = 'bytes=29360128 pages=7168 align_order=9'
    engine.REMOTE_PREFIX = '/data/local/tmp/eris-cma-trim4fit-'
    engine.TRIAL_SCOPE = 'one fixed 28 MiB / 7168-page trial; immediate release; no payload'
    return engine


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute-one-trial', action='store_true')
    parser.add_argument('--serial')
    parser.add_argument('--adb', default='/usr/bin/adb')
    args = parser.parse_args()
    if not args.execute_one_trial or not args.serial:
        parser.exit(2, 'No operation: explicit one-trial flag and serial required.\n')
    engine = load_engine()
    engine.run(REPO / 'private-diagnostics/cma-trim4fit-live-01',
               REPO / 'private-diagnostics/cma-trim4fit-live-authorization-01.json',
               (REPO / '.work/cma-trim4fit-module-src-01/q3_cma_trim4fit.ko').read_bytes(),
               engine.AdbTransport(args.adb, args.serial), consent=True)
