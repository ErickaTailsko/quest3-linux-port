"""Run trial.c with mocked allocator and staging decisions, then parse its reports."""
from pathlib import Path

here = Path(__file__).resolve().parent
original = here.parent / 'trim5-joint-fit/test-integration.py'
text = original.read_text()
stub = r'''
#include "joint.c"
#include "stage.h"
static int fail_stage;
int stage_trial(struct stream_state *s, struct joint_record *r, struct stage_counts *c) {
    assert(s->phase==STREAM_NEW && r->phase==JOINT_HELD && live==2);
    assert(r->request.dtb_file_bytes==698776 && self.refs==2 && !releases);
    probe_read();
    c->checked=6237;
    c->written=fail_stage ? 12 : 6237;
    if(fail_stage) return -EBADMSG;
    c->verified=c->rechecked=c->cleared=c->zeros=6237;
    c->wait_ns=5; c->line_before=c->line_after=64;
    return 0;
}
'''
for before, after in (
        ('q3_joint_trial', 'q3_retain_trial'), ('q3_joint_', 'q3_retain_'),
        ('#include "joint.h"', '#include "stage.h"'),
        ("helpers = helpers.replace('q3_small_exit'", "helpers = helpers.replace('payload_access=0', 'handoff=0').replace('q3_small_exit'"),
        ('#include "joint.c"', stub),
        ('i<8', 'i<9'), ('reset();limit=', 'reset();memset(&counts,0,sizeof(counts));limit='),
        ('release_fail=i>=6;', 'release_fail=i==6 || i==7;fail_stage=i==8;'),
        ('&& !live);', '&& live==(i==8?2U:0U));'),
        ('if(release_fail){', 'if(release_fail || fail_stage){'),
        ('== 24', '== 45'), ('range(0, 24, 3)', 'range(0, 45, 5)'),
        ('lines[i:i+3]', 'lines[i:i+5]'),
        ('0, 3, 2]', '0, 3, 2, 3]'), ('[False] * 2', '[False] * 3'),
        ("r['fit']", "r['stage_ok']"), ('False, True, False]', 'False, True, False, False]'),
        ('eight actual', 'nine actual'), ('PASS joint', 'PASS retention')):
    assert before in text
    text = text.replace(before, after)
ctx = dict(__file__=str(here / 'test-integration.py'))
exec(compile(text, str(original) + ':stage', 'exec'), ctx)
assert ctx['results'][8]['written'] == 12 and ctx['results'][8]['held'] == 3
assert ctx['results'][2]['zeros'] == 6237 and not ctx['results'][2]['handoff']
assert not ctx['results'][2]['wait_100ms_observed']
