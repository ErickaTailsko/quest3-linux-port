"""One synthetic CPU pattern trial. No payload input or address parameters."""
from pathlib import Path
import re
import runpy

HERE = Path(__file__).resolve().parent
ORIGINAL = runpy.run_path(str(HERE.parent / 'trim5-joint-fit/runner-03.py'))
JOINT = ORIGINAL['policy']
GEOMETRY = JOINT['GEOMETRY'] + ' pattern_pages=6237'
MODULE = JOINT['ROOT'] / '.work/trim5-pattern-src-01/trim5-pattern-trial/q3_pattern_trial.ko'
MODULE_HASH = '5de0435cca687a1ad085f95e427c06a5f53b44ab2928dbd4528a76fc7867db13'
MODULE_BYTES = 720120


def parse_report(data, attempt):
    if not isinstance(data, bytes) or len(data) > 1024 or not re.fullmatch('[a-f0-9]{32}', attempt):
        raise ValueError('invalid report or token')
    match = re.fullmatch(
        f'schema=1 attempt={attempt} {GEOMETRY}\n'.encode() +
        rb'identity=([01]) error=(0|-[1-9][0-9]{0,3}) pattern_ok=([01]) phase=([0-6]) '
        rb'peak=([0-3]) held=([0-3]) pinned=([01]) elapsed_ns=(0|[1-9][0-9]{0,19})\n'
        rb'written=(0|[1-9][0-9]{0,3}) verified=(0|[1-9][0-9]{0,3}) '
        rb'cleared=(0|[1-9][0-9]{0,3}) zeros=(0|[1-9][0-9]{0,3})\n'
        rb'payload_access=0 cache_publication_proven=0 dma_safety_proven=0 boot_ready=0\n', data)
    if not match:
        raise ValueError('foreign or malformed pattern report')
    identity, error, ok, phase, peak, held, pinned, elapsed, *counts = map(int, match.groups())
    if elapsed >= 1 << 64 or max(counts) > 6237:
        raise ValueError('counter overflow')
    if any(n and prev != 6237 for prev, n in zip(counts, counts[1:])):
        raise ValueError('impossible pass ordering')
    if ok and counts != [6237] * 4:
        raise ValueError('incomplete passes')
    if phase == 6 and identity and pinned and 0 < held <= peak:
        if error not in (-16, -22, -34, -5) or (ok and (peak != 3 or error != -16)):
            raise ValueError('inconsistent residual')
        if not ok and any(counts) and held != 3:
            raise ValueError('lost pattern handles')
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
    return dict(outcome=outcome, identity=bool(identity), error=error, pattern_ok=bool(ok),
                phase=phase, peak=peak, held=held, pinned=bool(pinned), elapsed_ns=elapsed,
                written=counts[0], verified=counts[1], cleared=counts[2], zeros=counts[3],
                cleanup_safe=not held and not pinned, payload_staged=False,
                dma_safety_proven=False, boot_ready=False)


def configure(engine):
    engine.NAME = 'q3_pattern_trial'
    engine.MODULE_HASH = MODULE_HASH
    engine.MODULE_BYTES = MODULE_BYTES
    engine.SYSFS = '/sys/kernel/q3_pattern_trial'
    engine.REPORT_GEOMETRY = GEOMETRY
    engine.REMOTE_PREFIX = '/data/local/tmp/eris-pattern-'
    engine.TRIAL_SCOPE = 'one synthetic pattern, check, clear, zero check on 6237 owned pages'
    engine.parse_report = parse_report
    return engine


def run_once(serial, *, consent=False):
    engine = configure(ORIGINAL['load_engine']())
    private = ORIGINAL['private']
    return engine.run(private / 'trim5-pattern-live-01',
                      private / 'trim5-pattern-live-authorization-01.json',
                      MODULE.read_bytes(), engine.AdbTransport('/usr/bin/adb', serial),
                      consent=consent)
