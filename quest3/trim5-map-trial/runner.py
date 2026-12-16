"""Single metadata-only trial. Fixed DT06 and artifact; no payload interface."""
from pathlib import Path
import re
import runpy

HERE = Path(__file__).resolve().parent
ORIGINAL = runpy.run_path(str(HERE.parent / 'trim5-joint-fit/runner-03.py'))
JOINT = ORIGINAL['policy']
GEOMETRY = JOINT['GEOMETRY'] + ' review_pages=7168'
MODULE = JOINT['ROOT'] / '.work/trim5-map-src-01/trim5-map-trial/q3_map_trial.ko'
MODULE_HASH = '4a15551a8445e910e1ae6c5776603854e7d1604028d8e8c4aa119774bc1ad579'
MODULE_BYTES = 587144


def parse_report(data, attempt):
    if not isinstance(data, bytes) or len(data) > 1024 or not re.fullmatch('[a-f0-9]{32}', attempt):
        raise ValueError('invalid report or token')
    match = re.fullmatch(
        f'schema=1 attempt={attempt} {GEOMETRY}\n'.encode() +
        rb'identity=([01]) error=(0|-[1-9][0-9]{0,3}) metadata_ok=([01]) phase=([0-6]) '
        rb'peak=([0-3]) held=([0-3]) pinned=([01]) elapsed_ns=(0|[1-9][0-9]{0,19})\n'
        rb'payload_access=0 writable_proven=0 dma_safety_proven=0 boot_ready=0\n', data)
    if not match:
        raise ValueError('foreign or malformed metadata report')
    identity, error, ok, phase, peak, held, pinned, elapsed = map(int, match.groups())
    if elapsed >= 1 << 64:
        raise ValueError('invalid duration')
    if phase == 6 and identity and pinned and 0 < held <= peak:
        if not ((error == -16 and (not ok or peak == 3)) or
                (error in (-22, -34) and not ok and held == peak == 3)):
            raise ValueError('inconsistent residual')
        outcome = 'uncertain-retained'
    elif held or pinned:
        raise ValueError('unexpected residual')
    elif (identity, error, ok, phase, peak) == (1, 0, 1, 4, 3):
        outcome = 'pair-observed'
    elif not identity and not ok and not phase and not peak and error in (-2, -22, -11):
        outcome = 'identity-rejected'
    elif identity and not ok and phase == 5 and error == -12 and peak < 3:
        outcome = 'allocation-null'
    elif identity and not ok and phase == 5 and error in (-19, -22) and not peak:
        outcome = 'pin-rejected' if error == -19 else 'precondition-rejected'
    elif identity and not ok and phase == 5 and error == -34 and peak == 3:
        outcome = 'invalid-range-released'
    else:
        raise ValueError('inconsistent transaction')
    return dict(outcome=outcome, identity=bool(identity), error=error, metadata_ok=bool(ok),
                phase=phase, peak=peak, held=held, pinned=bool(pinned), elapsed_ns=elapsed,
                cleanup_safe=not held and not pinned, writable_proven=False,
                dma_safety_proven=False, boot_ready=False)


def configure(engine):
    engine.NAME = 'q3_map_trial'
    engine.MODULE_HASH = MODULE_HASH
    engine.MODULE_BYTES = MODULE_BYTES
    engine.SYSFS = '/sys/kernel/q3_map_trial'
    engine.REPORT_GEOMETRY = GEOMETRY
    engine.REMOTE_PREFIX = '/data/local/tmp/eris-map-'
    engine.TRIAL_SCOPE = 'one 24+2+2 MiB metadata check; no payload; release if consistent'
    engine.parse_report = parse_report
    return engine


def run_once(serial, *, consent=False):
    engine = configure(ORIGINAL['load_engine']())
    private = ORIGINAL['private']
    return engine.run(private / 'trim5-map-live-01',
                      private / 'trim5-map-live-authorization-01.json',
                      MODULE.read_bytes(), engine.AdbTransport('/usr/bin/adb', serial),
                      consent=consent)
