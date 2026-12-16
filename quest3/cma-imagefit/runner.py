#!/usr/bin/env python3
"""Fixed imagefit policy over the tested one-shot transport, no retry/resume."""
import argparse
import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MODULE_HASH = '29e5386476b299e884dd7686c9a12f4f13b82c18ad37b0b4f3faed28b7ff07f7'
MODULE_BYTES = 290896


def load_engine():
    # Fresh module instance: never mutate the original small runner's instance.
    spec = importlib.util.spec_from_file_location(
        'imagefit_one_shot_engine', REPO / 'quest3/cma-small-allocation/runner.py')
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    engine.NAME = 'q3_cma_imagefit'
    engine.MODULE_HASH = MODULE_HASH
    engine.MODULE_BYTES = MODULE_BYTES
    engine.SYSFS = '/sys/kernel/q3_cma_imagefit'
    engine.REPORT_GEOMETRY = 'bytes=32768000 pages=8000 align_order=9'
    engine.REMOTE_PREFIX = '/data/local/tmp/eris-cma-imagefit-'
    engine.TRIAL_SCOPE = 'one 32768000-byte / 8000-page trial; immediate release; no payload'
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
    engine.run(REPO / 'private-diagnostics/cma-imagefit-live-01',
               REPO / 'private-diagnostics/cma-imagefit-live-authorization-01.json',
               (REPO / '.work/cma-imagefit-module-src-01/q3_cma_imagefit.ko').read_bytes(),
               engine.AdbTransport(args.adb, args.serial), consent=True)
