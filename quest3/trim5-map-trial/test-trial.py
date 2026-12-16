"""Use the shared mock-only transaction tests with the metadata protocol."""
import json
from pathlib import Path
import runner

here = Path(__file__).resolve().parent
joint = here.parent / 'trim5-joint-fit'
engine = runner.configure(runner.JOINT['load_engine']())
record = json.loads((here / 'build-verification.json').read_text())
assert engine.MODULE_HASH == record['module_sha256'] and engine.MODULE_BYTES == record['module_bytes']
for name, digest in record['source_sha256'].items():
    assert engine.digest((here / name).read_bytes()) == digest
fixture = (joint / 'test-runner.py').read_text()
fixture = fixture[:fixture.index('m = runner.load_engine()')] + fixture[fixture.index('payload = b'): ]
fixture = fixture.replace('identity error fit phase', 'identity error metadata_ok phase')
fixture = fixture.replace('dma_safety_proven=0', 'writable_proven=0')
fixture = fixture.replace('cache_publication_proven=0', 'dma_safety_proven=0')
fixture = fixture.replace('eris-joint-', 'eris-map-').replace("b'fit=1'", "b'metadata_ok=1'")
fixture = fixture.replace('PASS joint', 'PASS map')
context = dict(__file__=str(here / 'test-trial.py'), m=engine,
               anchor=json.loads((here.parent / 'cma-trim5fit/dtb-anchor-review.json').read_text()))
exec(compile(fixture, 'map-fixture', 'exec'), context)
good = context['good']
for bad in (good.replace(b'review_pages=7168', b'review_pages=6237'),
            good.replace(b'writable_proven=0', b'writable_proven=1'),
            good.replace(b'metadata_ok=1', b'metadata_ok=0'),
            good.replace(b'payload_access=0', b'payload_access=1')):
    context['rejected'](runner.parse_report, bad, context['TOKEN'])

# Run real init/report/exit functions. The separate page fixture exercises
# review.c; here substitute only its decisions, including a frozen observation.
text = (joint / 'test-integration.py').read_text()
for before, after in (
        ('q3_joint_trial', 'q3_map_trial'), ('q3_joint_', 'q3_map_'),
        ('#include "joint.h"', '#include "../trim5-stream/stream.h"'),
        ('#include "joint.c"', '''#include "joint.c"
#define Q3_METADATA_ONLY
#include "stream.c"
static int observation;
int stream_review(const struct stream_state *s, const struct joint_record *r) {
    assert(s->phase==STREAM_CHECK && r->phase==JOINT_HELD && live==2);
    assert(r->request.dtb_file_bytes==698776 && self.refs==2 && !releases);
    return observation;
}'''),
        ('i<8', 'i<9'), ('reset();limit=', 'reset();memset(&observed,0,sizeof(observed));limit='),
        ('release_fail=i>=6;', 'release_fail=i==6 || i==7;observation=i==8?-ERANGE:0;'),
        ('&& !live);', '&& live==(i==8?2U:0U));'),
        ('if(release_fail){', 'if(release_fail || observation){'),
        ('== 24', '== 27'), ('range(0, 24', 'range(0, 27'),
        ('0, 3, 2]', '0, 3, 2, 3]'), ('[False] * 2', '[False] * 3'),
        ("r['fit']", "r['metadata_ok']"), ('False, True, False]', 'False, True, False, False]'),
        ('eight actual', 'nine actual'), ('PASS joint', 'PASS map')):
    assert before in text
    text = text.replace(before, after)
exec(compile(text, 'map-integration', 'exec'), dict(__file__=str(here / 'test-trial.py')))
