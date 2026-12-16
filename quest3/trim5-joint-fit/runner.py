"""Fixed joint trial policy. Importing this file does not contact a device."""
import importlib.util
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
GEOMETRY = 'image_pages=6144 buddy_order=9 buddy_count=2'
MODULE = ROOT / '.work/trim5-joint-src-02/trim5-joint-fit/q3_joint_trial.ko'
PRIVATE = ROOT / 'private-diagnostics'


def parse_report(data, attempt):
    if not isinstance(data, bytes) or len(data) > 1024 or not re.fullmatch('[a-f0-9]{32}', attempt):
        raise ValueError('invalid report or token')
    match = re.fullmatch(
        f'schema=1 attempt={attempt} {GEOMETRY}\n'.encode() +
        rb'identity=([01]) error=(0|-[1-9][0-9]{0,3}) fit=([01]) phase=([0-6]) '
        rb'peak=([0-3]) held=([0-3]) pinned=([01]) elapsed_ns=(0|[1-9][0-9]{0,19})\n'
        rb'payload_access=0 dma_safety_proven=0 cache_publication_proven=0 boot_ready=0\n', data)
    if not match:
        raise ValueError('foreign or malformed report')
    identity, error, fit, phase, peak, held, pinned, elapsed = map(int, match.groups())
    if elapsed >= 1 << 64:
        raise ValueError('elapsed overflow')
    if phase == 6 and identity and error == -16 and pinned and 0 < held <= peak:
        if fit and peak != 3:
            raise ValueError('fit without three grants')
        outcome = 'uncertain-retained'
    elif held or pinned:
        raise ValueError('unexpected residual')
    elif (identity, error, fit, phase, peak) == (1, 0, 1, 4, 3):
        outcome = 'pair-observed'
    elif not identity and not fit and not phase and not peak and error in (-2, -22, -11):
        outcome = 'identity-rejected'
    elif identity and not fit and phase == 5 and error == -12 and peak < 3:
        outcome = 'allocation-null'
    elif identity and not fit and phase == 5 and error in (-19, -22) and not peak:
        outcome = 'pin-rejected' if error == -19 else 'precondition-rejected'
    elif identity and not fit and phase == 5 and error == -34 and peak == 3:
        outcome = 'invalid-range-released'
    else:
        raise ValueError('inconsistent transaction')
    return dict(outcome=outcome, identity=bool(identity), error=error, fit=bool(fit),
                phase=phase, peak=peak, held=held, pinned=bool(pinned), elapsed_ns=elapsed,
                cleanup_safe=not held and not pinned, boot_ready=False)


def load_engine():
    spec = importlib.util.spec_from_file_location(
        'joint_engine', ROOT / 'quest3/cma-small-allocation/runner.py')
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    engine.NAME = 'q3_joint_trial'
    engine.MODULE_HASH = '3ac4c6d2d4f34aa82e43540509abfd8a43e3c7714bc0d59f6a841d04f415bf0b'
    engine.MODULE_BYTES = 444048
    engine.DTB_HASH = '0830ff45d8391cb6dbf6ac013b0326a527a4c3a12dc5602a1dcfca18d606ea1a'
    engine.SYSFS = '/sys/kernel/q3_joint_trial'
    engine.REPORT_GEOMETRY = GEOMETRY
    engine.REMOTE_PREFIX = '/data/local/tmp/eris-joint-'
    engine.TRIAL_SCOPE = 'one 24+2+2 MiB geometry trial with immediate unwind; no payload'
    engine.parse_report = parse_report
    return engine


def run_once(serial, *, consent=False):
    engine = load_engine()
    return engine.run(PRIVATE / 'trim5-joint-live-01',
                      PRIVATE / 'trim5-joint-live-authorization-01.json',
                      MODULE.read_bytes(), engine.AdbTransport('/usr/bin/adb', serial),
                      consent=consent)
