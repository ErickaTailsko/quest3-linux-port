#!/usr/bin/env python3
"""Actual diagnostic C bodies/observer against host mocks and UBSan, no kernel."""
import ast
import os
from pathlib import Path
import re
import subprocess
import tempfile

here = Path(__file__).resolve().parent
repo = here.parents[1]
tree = ast.parse((here.parent / 'cma-small-allocation/test-small.py').read_text())
fixtures = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body
            if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
            and n.targets[0].id in ('harness', 'tests')}
source = (here / 'q3_cma_diag.c').read_text()
observer = (here / 'observer.h').read_text()
for forbidden in ('__nocfi', 'kallsyms', 'kprobe', 'alloc_contig_range(', 'area->',
                  '__GFP_ZERO', 'phys_to_virt(', 'schedule_work(', 'msleep('):
    assert forbidden not in source + observer
assert source.count('= cma_alloc(') == source.count('= cma_release(') == 1
assert '#define REQUEST_PAGES 7168U' in source
callbacks = observer[observer.index('static bool diag_accept'):observer.index('static void diag_find')]
for forbidden in ('printk(', 'snprintf(', 'mutex_', 'cma_alloc(', 'module_put(', 'kmalloc('):
    assert forbidden not in callbacks
observer = re.sub(r'^#include.*\n', '', observer, flags=re.M)
body = source[source.index('struct fit_record {'):source.index('module_init(')]
harness = fixtures['harness'].replace('"q3_cma_small"', '"q3_cma_diag"')
harness = harness.replace('self.refs==1 && files==1', 'self.refs>=1 && files==1')
harness = harness.replace('self.refs==2);self.refs--', 'self.refs>=2);self.refs--')
harness = harness.replace('count==512', 'count==7168')
harness = harness.replace('assert(self.refs==2 &&', 'assert(self.refs==3 &&')
harness = harness.replace('allocs==1 && self.refs==2', 'allocs==1 && self.refs==3')
harness = harness.replace('assert(allocs==0);allocs++;probe_read();',
                          'assert(allocs==0);allocs++;probe_read();emit_trace();')
harness = harness.replace('static void probe_read(void);',
                          'static void probe_read(void);\nstatic void emit_trace(void);')
extra = r'''
#include <stddef.h>
#define PAGE_SIZE (1UL << PAGE_SHIFT)
#define static_assert _Static_assert
#define WRITE_ONCE(x,v) ((x)=(v))
struct task_struct { int unused; } task, other_task;
static struct task_struct *current=&task;
static bool irq;
static bool in_interrupt(void) { return irq; }
struct cma_alloc_info {
    unsigned long nr_migrated,nr_reclaimed,nr_mapped;
    unsigned nr_isolate_fail,nr_migrate_fail,nr_test_fail;
};
struct tracepoint { const char *name; };
static struct tracepoint tps[]={{"cma_alloc_start"},{"cma_alloc_busy_retry"},
                              {"cma_alloc_finish"},{"cma_alloc_info"}};
static void *probes[4], *probe_data[4];
static int fail_register=-1,fail_unregister=-1,missing_trace=-1,duplicate_trace=-1;
static unsigned reg_calls,unreg_calls,drains,trace_mode;
static void for_each_kernel_tracepoint(void (*fn)(struct tracepoint *,void *),void *data) {
    for(unsigned i=0;i<4;i++) {
        if((int)i!=missing_trace)fn(&tps[i],data);
        if((int)i==duplicate_trace)fn(&tps[i],data);
    }
}
static int tracepoint_probe_register(struct tracepoint *tp,void *fn,void *data) {
    unsigned i=(unsigned)(tp-tps);assert(i<4 && self.refs==2 && !probes[i]);reg_calls++;
    if((int)i==fail_register)return -ENOMEM;
    probes[i]=fn;probe_data[i]=data;return 0;
}
static int tracepoint_probe_unregister(struct tracepoint *tp,void *fn,void *data) {
    unsigned i=(unsigned)(tp-tps);assert(i<4 && self.refs>=2 && probes[i]==fn && probe_data[i]==data);unreg_calls++;
    if((int)i==fail_unregister)return -EIO;
    probes[i]=probe_data[i]=NULL;return 0;
}
static void tracepoint_synchronize_unregister(void) {
    for(unsigned i=0;i<4;i++)assert(!probes[i]);
    drains++;
}
static void check_trace_callback_type_cma_alloc_start(void (*fn)(void *,const char *,unsigned,unsigned)){(void)fn;}
static void check_trace_callback_type_cma_alloc_busy_retry(void (*fn)(void *,const char *,unsigned long,const struct page *,unsigned,unsigned)){(void)fn;}
static void check_trace_callback_type_cma_alloc_finish(void (*fn)(void *,const char *,unsigned long,const struct page *,unsigned,unsigned)){(void)fn;}
static void check_trace_callback_type_cma_alloc_info(void (*fn)(void *,const char *,const struct page *,unsigned,unsigned,struct cma_alloc_info *)){(void)fn;}
'''
helpers = fixtures['tests'][:fixtures['tests'].index('int main(void) {')]
helpers = helpers.replace('small_record', 'fit_record').replace('q3_small_', 'q3_diag_')
helpers = helpers.replace('record=(struct fit_record){0};',
    '''observer=(struct diag_observer){0};irq=false;current=&task;trace_mode=0;
    fail_register=fail_unregister=missing_trace=duplicate_trace=-1;
    reg_calls=unreg_calls=drains=0;
    for(unsigned i=0;i<4;i++)probes[i]=probe_data[i]=NULL;
    record=(struct fit_record){0};''')
tests = r'''
static void emit_trace(void) {
    struct cma_alloc_info info={0};
    const struct page *p=alloc_null?NULL:&allocated_page;
    assert(observer.mask==15 && observer.active && current==&task);
    if(trace_mode==1)info.nr_isolate_fail=1;
    if(trace_mode==2)info.nr_migrate_fail=1;
    if(trace_mode==3)info.nr_test_fail=1;
    if(trace_mode==4)irq=true;
    if(trace_mode==5)current=&other_task;
    diag_start(&observer,"linux,cma",7168,9);
    if(trace_mode==6)diag_start(&observer,"linux,cma",7168,9);
    if(trace_mode==7)for(unsigned i=0;i<70;i++)diag_busy(&observer,"linux,cma",0,NULL,7168,9);
    if(trace_mode==2)diag_busy(&observer,"linux,cma",0,NULL,7168,9);
    diag_finish(&observer,"linux,cma",0,p,7168,9);
    diag_info(&observer,"linux,cma",p,7168,9,&info);
    irq=false;current=&task;
}
int main(void) {
    reset();missing_node=true;identity_refused(0);
    reset();assert(!q3_diag_init());assert(record.acquired && record.release_ok);
    assert(observer.phase==3 && !observer.bad && observer.finish_page && observer.info_page);
    assert(observer.events==3 && !observer.mask && observer.drained && !observer.pinned);
    assert(pins==2 && unpins==2 && self.refs==1 && reg_calls==4 && unreg_calls==4 && drains==1);
    report_only();assert(!normal_unload());
    for(unsigned mode=0;mode<8;mode++){
        reset();alloc_null=true;trace_mode=mode;assert(!q3_diag_init());
        assert(!record.acquired && !record.held && !record.pinned && self.refs==1);
        assert(!observer.mask && observer.drained && !observer.pinned);
        if(mode<4)assert(observer.phase==3 && !observer.bad);
        if(mode==1)assert(observer.isolate_fail==1);
        if(mode==2)assert(observer.migrate_fail==1 && observer.busy==1);
        if(mode==3)assert(observer.test_fail==1);
        if(mode==4 || mode==6 || mode==7)assert(observer.bad);
        if(mode==5)assert(observer.events==0);
        report_only();assert(!normal_unload());
    }
    for(int i=0;i<4;i++){
        reset();missing_trace=i;assert(!q3_diag_init() && !allocs && !reg_calls);
        assert(observer.setup_error==-ENOENT && observer.drained && !observer.pinned);
        assert(!normal_unload());
        reset();duplicate_trace=i;assert(!q3_diag_init() && !allocs && !reg_calls);
        assert(observer.setup_error==-ENOENT && self.refs==1);assert(!normal_unload());
        reset();fail_register=i;assert(!q3_diag_init() && !allocs);
        assert(observer.setup_error==-ENOMEM && reg_calls==(unsigned)i+1);
        assert(unreg_calls==(unsigned)i && !observer.mask && observer.drained && self.refs==1);
        assert(!normal_unload());
        reset();alloc_null=true;fail_unregister=i;assert(!q3_diag_init());
        assert(observer.detach_error==-EIO && observer.mask && observer.pinned);
        assert(!observer.drained && drains==0 && self.refs==2);
        assert(normal_unload()==-EBUSY);
        q3_diag_exit();assert(warnings==1 && files==1);
    }
    reset();pin_fail=true;assert(!q3_diag_init() && !allocs && !reg_calls);
    assert(observer.setup_error==-EAGAIN && self.refs==1);assert(!normal_unload());
    reset();release_fail=true;assert(!q3_diag_init());
    assert(record.held && record.pinned && !observer.pinned && !observer.mask && observer.drained);
    assert(self.refs==2 && releases==1 && normal_unload()==-EBUSY);
    reset();format_negative=true;assert(q3_diag_init()==-EOVERFLOW && self.refs==1);
    assert(!observer.mask && observer.drained && !report_ready);
    reset();format_large=true;fail_unregister=3;assert(!q3_diag_init());
    assert(observer.pinned && self.refs==2 && !report_ready && files==1);
    reset();allocated_page.pa=rmem.base+3*BASE_ALIGN_BYTES;assert(!q3_diag_init());
    assert(record.error==-ERANGE && record.release_ok && self.refs==1);assert(!normal_unload());
    puts("PASS actual diagnostic C: typed callbacks, task/IRQ/nesting/overflow filters, fixed pair, discovery/setup partial failures, reverse detach+drain, residual pins and report failures; mocks only");
}
'''
root = repo / 'private-diagnostics/host-test-tmp'
root.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(prefix='cma-diag-c-', dir=root) as temporary:
    p = Path(temporary)
    (p / 'test.c').write_text(harness + extra + observer + body + helpers + tests)
    subprocess.run([os.environ.get('CC', 'cc'), '-std=gnu11', '-Wall', '-Wextra', '-Werror',
                    '-fsanitize=undefined', '-fno-sanitize-recover=all',
                    str(p / 'test.c'), '-o', str(p / 'test')], check=True, timeout=60)
    subprocess.run([str(p / 'test')], check=True, timeout=10)
