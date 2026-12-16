#!/usr/bin/env python3
"""One fixed 24 MiB default-CMA trial with immediate release."""
import argparse
import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MODULE_HASH = '0459795f59baf230137494314e93c1d7397fd1f319c43a72175122ab542b8f5b'
MODULE_BYTES = 290896
DTB_HASH = '0830ff45d8391cb6dbf6ac013b0326a527a4c3a12dc5602a1dcfca18d606ea1a'


def load_engine():
    spec = importlib.util.spec_from_file_location(
        'trim5fit_one_shot_engine', REPO / 'quest3/cma-small-allocation/runner.py')
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    engine.NAME = 'q3_cma_trim5fit'
    engine.MODULE_HASH = MODULE_HASH
    engine.MODULE_BYTES = MODULE_BYTES
    engine.DTB_HASH = DTB_HASH
    engine.SYSFS = '/sys/kernel/q3_cma_trim5fit'
    engine.REPORT_GEOMETRY = 'bytes=25165824 pages=6144 align_order=9'
    engine.REMOTE_PREFIX = '/data/local/tmp/eris-cma-trim5fit-'
    engine.TRIAL_SCOPE = 'one fixed 24 MiB / 6144-page trial; immediate release; no payload'
    return engine


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute-one-trial', action='store_true')
    parser.add_argument('--serial')
    args = parser.parse_args()
    if not args.execute_one_trial or not args.serial:
        parser.exit(2, 'No operation: explicit one-trial flag and serial required.\n')
    engine = load_engine()
    engine.run(REPO / 'private-diagnostics/cma-trim5fit-live-01',
               REPO / 'private-diagnostics/cma-trim5fit-live-authorization-01.json',
               (REPO / '.work/cma-trim5fit-module-src-01/q3_cma_trim5fit.ko').read_bytes(),
               engine.AdbTransport('/usr/bin/adb', args.serial), consent=True)
