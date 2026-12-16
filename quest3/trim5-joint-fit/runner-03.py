"""Joint trial bound to the reviewed raw DT06 and a separate one-use guard."""
import json
from pathlib import Path
import runpy

policy = runpy.run_path(str(Path(__file__).with_name('runner.py')))
private = policy['PRIVATE']
REVIEW = '8dec73085dfaadf9ff0e3900d4d4f88a6b5d70198d603f4341f95f9ea93ffd29'


def load_engine():
    engine = policy['load_engine']()
    capture = private / 'buddy-imagefit-dtb-capture-06'
    raw = (capture / 'comparison.json').read_bytes()
    if engine.digest(raw) != REVIEW:
        raise ValueError('unreviewed comparison')
    review = json.loads(raw)
    if (review['old_sha256'] != engine.DTB_HASH or not review['rpc_only'] or
            engine.digest((capture / 'live.dtb').read_bytes()) != review['new_sha256']):
        raise ValueError('DT06 mismatch')
    engine.DTB_HASH = review['new_sha256']
    return engine


def run_once(serial, *, consent=False):
    engine = load_engine()
    return engine.run(private / 'trim5-joint-live-03',
                      private / 'trim5-joint-live-authorization-03.json',
                      policy['MODULE'].read_bytes(), engine.AdbTransport('/usr/bin/adb', serial),
                      consent=consent)
