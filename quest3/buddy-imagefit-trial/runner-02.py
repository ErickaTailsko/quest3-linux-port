#!/usr/bin/env python3
"""Fresh fixed buddy intent for the fully captured/reviewed post-restart DT."""
import argparse
import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MODULE_HASH = '7464c6a8ea4f53bfbcef6c44ba7f8403a20058fd8435cd458b7650dcf31d4d31'
MODULE_BYTES = 394016
DTB_HASH = 'e0974cc9231a10836836d6cbe4e32cbb822314f510da7f95c3eccbee120e937b'
spec = importlib.util.spec_from_file_location('buddy_trial_original_policy',
                                             Path(__file__).with_name('runner.py'))
original = importlib.util.module_from_spec(spec)
spec.loader.exec_module(original)
GEOMETRY = original.GEOMETRY
parse_report = original.parse_report


def load_engine():
    engine = original.load_engine()
    if engine.MODULE_HASH != MODULE_HASH or engine.MODULE_BYTES != MODULE_BYTES:
        raise ValueError('original artifact pin changed')
    engine.DTB_HASH = DTB_HASH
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
    engine.run(REPO / 'private-diagnostics/buddy-imagefit-live-02',
               REPO / 'private-diagnostics/buddy-imagefit-live-authorization-02.json',
               (REPO / '.work/buddy-imagefit-trial-module-src-01/q3_buddy_trial.ko').read_bytes(),
               engine.AdbTransport(args.adb, args.serial), consent=True)
