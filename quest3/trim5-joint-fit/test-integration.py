"""Feed actual trial.c reports to the joint policy using synthetic providers."""
import ast
from pathlib import Path
import subprocess
import tempfile
import runner

here = Path(__file__).resolve().parent
tree = ast.parse((here.parent / 'cma-small-allocation/test-small.py').read_text())
fixtures = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body
            if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
            and n.targets[0].id in ('harness', 'tests')}
harness = fixtures['harness'].replace('q3_cma_small', 'q3_joint_trial').replace('count==512', 'count==6144')
harness = harness.replace('static u64 page_to_phys', 'static struct page blocks[2];\nstatic u64 page_to_phys')
harness = harness.replace('p==&allocated_page && allocs', '(p==&allocated_page || p==blocks || p==blocks+1) && allocs')
trial = (here / 'trial.c').read_text()
trial = trial[trial.index('#include "joint.h"'):trial.index('module_init(')]
helpers = fixtures['tests'].split('static void identity_refused')[0]
helpers = helpers.replace('record=(struct small_record)', 'allocation=(struct joint_record)')
helpers = helpers.replace('q3_small_exit', 'q3_joint_exit').replace('capacity_32mib_proven', 'boot_ready')
providers = r'''
#define Q3RL_HOST_TEST
#define MAX_ORDER 11
static unsigned live, limit;
static struct page *alloc_pages(unsigned flags, unsigned order) {
    assert(flags==7 && order==9 && live<2 && self.refs==2);
    probe_read();
    if(live==limit)return NULL;
    blocks[live].pa=rmem.base+requested+live*(2ULL<<20);
    return &blocks[live++];
}
static void __free_pages(struct page *p,unsigned order) {
    assert(live && order==9 && p==blocks+live-1 && self.refs==2 && !releases);
    probe_read();live--;
}
#include "joint.c"
'''
main = r'''
int main(void) {
    assert(q3_joint_init()==-EACCES);
    for(int i=0;i<8;i++){
        reset();limit=i<2?i:2;
        alloc_null=i==3;pin_fail=i==4;change_priv=i==5;
        release_fail=i>=6;
        if(i==7)limit=1;
        assert(!q3_joint_init() && !live);
        report_only();fputs(report,stdout);
        if(release_fail){
            assert(normal_unload()==-EBUSY && allocation.pages[0]==&allocated_page && files==1);
        }else{
            assert(!normal_unload() && !files && !warnings && !allocation.count);
        }
    }
}
'''
with tempfile.TemporaryDirectory(dir='/tmp/opencode') as tmp:
    exe = Path(tmp) / 'fixture'
    subprocess.run(['cc', '-I', str(here), '-Wall', '-Wextra', '-Werror', '-fsanitize=undefined',
                    '-fno-sanitize-recover=all', '-o', str(exe), '-x', 'c', '-'],
                   input=harness + providers + trial + helpers + main, text=True, check=True)
    lines = subprocess.check_output([exe], timeout=10).splitlines(keepends=True)
    assert len(lines) == 24
    results = [runner.parse_report(b''.join(lines[i:i+3]), '0123456789abcdef' * 2)
               for i in range(0, 24, 3)]
    assert [r['peak'] for r in results] == [1, 2, 3, 0, 0, 0, 3, 2]
    assert [r['cleanup_safe'] for r in results] == [True] * 6 + [False] * 2
    assert [r['fit'] for r in results] == [False, False, True, False, False, False, True, False]
print('PASS joint trial: eight actual C reports, partial grants, self-pin and unload policy')
