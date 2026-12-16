"""Apply the fake transport and failure-freeze cases to the five-pass report."""
from pathlib import Path

here = Path(__file__).resolve().parent
original = here.parent / 'trim5-pattern-trial/test-runner.py'
text = original.read_text()
for before, after in (
        ('pattern_ok', 'stage_ok'), ('pattern_pages', 'stage_pages'),
        ('payload_access', 'handoff'), ('eris-pattern-', 'eris-stage-'),
        ('written={count}', 'checked={count} written={count}'),
        ("(b'written=6237'", "(b'checked=6237', b'written=6237'"),
        ('PASS pattern', 'PASS staging')):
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
