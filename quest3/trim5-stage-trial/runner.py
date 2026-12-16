"""One private trim5 staging trial. No address parameters or handoff."""
from pathlib import Path
import re
import runpy

HERE = Path(__file__).resolve().parent
ORIGINAL = runpy.run_path(str(HERE.parent / 'trim5-joint-fit/runner-03.py'))
JOINT = ORIGINAL['policy']
GEOMETRY = JOINT['GEOMETRY'] + ' stage_pages=6237'
MODULE = ORIGINAL['private'] / 'trim5-stage-build-01/src/trim5-stage-trial/q3_stage_trial.ko'
MODULE_HASH = 'f24075d714038edbb4f1ee1fd05be09957f0382b1fc23f8fad33d411a4757485'
MODULE_BYTES = 24668976


def parse_report(data, attempt):
    if not isinstance(data, bytes) or len(data) > 1024 or not re.fullmatch('[a-f0-9]{32}', attempt):
        raise ValueError('invalid report or token')
    match = re.fullmatch(
        f'schema=1 attempt={attempt} {GEOMETRY}\n'.encode() +
        rb'identity=([01]) error=(0|-[1-9][0-9]{0,3}) stage_ok=([01]) phase=([0-6]) '
        rb'peak=([0-3]) held=([0-3]) pinned=([01]) elapsed_ns=(0|[1-9][0-9]{0,19})\n'
        rb'checked=(0|[1-9][0-9]{0,3}) written=(0|[1-9][0-9]{0,3}) verified=(0|[1-9][0-9]{0,3}) '
        rb'cleared=(0|[1-9][0-9]{0,3}) zeros=(0|[1-9][0-9]{0,3})\n'
        rb'handoff=0 cache_publication_proven=0 dma_safety_proven=0 boot_ready=0\n', data)
    if not match:
        raise ValueError('foreign or malformed stage report')
    identity, error, ok, phase, peak, held, pinned, elapsed, *counts = map(int, match.groups())
    if elapsed >= 1 << 64 or max(counts) > 6237:
        raise ValueError('counter overflow')
    if any(n and prev != 6237 for prev, n in zip(counts, counts[1:])):
        raise ValueError('impossible pass ordering')
    if ok and counts != [6237] * 5:
        raise ValueError('incomplete passes')
    if phase == 6 and identity and pinned and 0 < held <= peak:
        if error not in (-16, -22, -34, -5, -74) or (ok and (peak != 3 or error != -16)):
            raise ValueError('inconsistent residual')
        if not ok and any(counts) and held != 3:
            raise ValueError('lost stage handles')
        outcome = 'uncertain-retained'
    elif held or pinned or (not ok and any(counts)):
        raise ValueError('unexpected residual or partial writes')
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
    return dict(outcome=outcome, identity=bool(identity), error=error, stage_ok=bool(ok),
                phase=phase, peak=peak, held=held, pinned=bool(pinned), elapsed_ns=elapsed,
                checked=counts[0], written=counts[1], verified=counts[2], cleared=counts[3], zeros=counts[4],
                cleanup_safe=not held and not pinned, handoff=False, cache_publication_proven=False,
                dma_safety_proven=False, boot_ready=False)


def configure(engine):
    engine.NAME = 'q3_stage_trial'
    engine.MODULE_HASH = MODULE_HASH
    engine.MODULE_BYTES = MODULE_BYTES
    engine.SYSFS = '/sys/kernel/q3_stage_trial'
    engine.REPORT_GEOMETRY = GEOMETRY
    engine.REMOTE_PREFIX = '/data/local/tmp/eris-stage-'
    engine.TRIAL_SCOPE = 'one trim5 file staging, SHA256 readback, clear and zero check; no boot'
    engine.parse_report = parse_report
    return engine


def run_once(serial, *, consent=False):
    engine = configure(ORIGINAL['load_engine']())
    private = ORIGINAL['private']
    return engine.run(private / 'trim5-stage-live-01',
                      private / 'trim5-stage-live-authorization-01.json',
                      MODULE.read_bytes(), engine.AdbTransport('/usr/bin/adb', serial),
                      consent=consent)
