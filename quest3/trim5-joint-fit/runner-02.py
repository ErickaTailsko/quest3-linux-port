"""Separate one-use journal for the joint trial after transport recovery."""
from pathlib import Path
import runpy

policy = runpy.run_path(str(Path(__file__).with_name('runner.py')))
private = policy['PRIVATE']


def run_once(serial, *, consent=False, prior_transfer_resolved=False):
    if not prior_transfer_resolved or not consent:
        raise RuntimeError('prior transfer unresolved or consent missing')
    engine = policy['load_engine']()
    return engine.run(private / 'trim5-joint-live-02',
                      private / 'trim5-joint-live-authorization-02.json',
                      policy['MODULE'].read_bytes(), engine.AdbTransport('/usr/bin/adb', serial),
                      consent=True)
