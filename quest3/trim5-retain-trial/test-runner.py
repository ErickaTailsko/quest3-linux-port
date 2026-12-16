"""Exercise the six-pass report, observation limits and simulated transport."""
from pathlib import Path

here = Path(__file__).resolve().parent
original = here.parent / 'trim5-pattern-trial/test-runner.py'
text = original.read_text()
for before, after in (
        ('pattern_ok', 'stage_ok'), ('pattern_pages', 'stage_pages'),
        ('payload_access', 'handoff'), ('eris-pattern-', 'eris-retain-'),
        ('elapsed_ns=10', 'elapsed_ns=200000000'),
        ('cleared={count}', 'rechecked={count} cleared={count}'),
        ("'handoff=0 cache", "f'wait_ns={103000000 if count else 0} line_before={64 if count else 0} line_after={64 if count else 0}\\n'\n            'handoff=0 cache"),
        ('verified=6237 cleared=6237', 'verified=6237 rechecked=6237 cleared=6237'),
        ('verified=17 cleared=0', 'verified=17 rechecked=0 cleared=0'),
        ("assert not m.parse_report(partial", "partial = partial.replace(b'wait_ns=103000000 line_before=64 line_after=64', b'wait_ns=0 line_before=0 line_after=0')\nassert not m.parse_report(partial"),
        ('written={count}', 'checked={count} written={count}'),
        ("(b'written=6237'", "(b'checked=6237', b'written=6237'"),
        ('PASS pattern', 'PASS retention')):
    assert before in text
    text = text.replace(before, after)
ctx = dict(__file__=str(here / 'test-runner.py'))
exec(compile(text, str(original) + ':stage', 'exec'), ctx)
parse = ctx['m'].parse_report
token = ctx['TOKEN']
assert not parse(ctx['partial'].replace(b'error=-5', b'error=-74'), token)['cleanup_safe']
for wrong in (b'checked=1', b'checked=06237', b'checked=6238', b'checked=0'):
    ctx['rejected'](parse, ctx['good'].replace(b'checked=6237', wrong), token)
ctx['rejected'](parse, ctx['good'].replace(b'checked=6237 ', b''), token)
good = ctx['good']
assert parse(good, token)['wait_100ms_observed']
for old, new in ((b'rechecked=6237', b'rechecked=6236'), (b'wait_ns=103000000', b'wait_ns=0'),
                 (b'line_after=64', b'line_after=63'), (b'wait_ns=103000000', b'wait_ns=200000001')):
    ctx['rejected'](parse, good.replace(old, new), token)
for value in (b'0', b'128'):
    parsed = parse(good.replace(b'line_after=64', b'line_after=' + value), token)
    assert parsed['cleanup_safe'] and not parsed['equal_nonzero_samples'] and not parsed['cache_publication_proven']
