#!/usr/bin/env python3
"""Actual wrapper + core C, mocked kernel APIs/UBSan; never loads a module."""
import os
from pathlib import Path
import re
import subprocess
import tempfile

here = Path(__file__).resolve().parent
core = here.parent / 'buddy-imagefit'
source = (here / 'trial.c').read_text()
header = re.sub(r'^#include.*\n', '', (core / 'buddy_fit.h').read_text(), flags=re.M)
body = (core / 'buddy_fit.c').read_text()
body = body[body.index('static int q3_buddy_geometry'):]
trial = source[source.index('static struct q3_buddy_fit allocation;'):source.index('module_init(')]
assert '__initdata' not in source and '__initconst' not in source
assert re.findall(r'^module_param(?:_string)?\((\w+)', source, re.M) == ['run_once', 'attempt']
for flag in ('CONFIG_CFI_PERMISSIVE', 'CONFIG_MODULE_FORCE_LOAD',
             'CONFIG_MODULE_FORCE_UNLOAD', 'CONFIG_OF_DYNAMIC', 'CONFIG_OF_OVERLAY',
             'CONFIG_ARM64_PTR_AUTH', 'CONFIG_ARM64_BTI_KERNEL', 'CONFIG_MODVERSIONS'):
    assert flag in source
show = trial[trial.index('static ssize_t report_show'):trial.index('static struct kobj_attribute')]
assert 'q3_buddy_fit_' not in show and 'smp_load_acquire' in show
exit_body = trial[trial.index('static void __exit'):]
assert 'q3_buddy_fit_release' not in exit_body and '__free_pages' not in exit_body
assert trial.index('sysfs_create_file(') < trial.index('q3_buddy_fit_acquire(')
calls = set(re.findall(r'\b([A-Za-z_]\w*)\s*\(',
                       re.sub(r'/\*.*?\*/', '', trial, flags=re.S)))
assert calls <= {'module_param', 'module_param_string', 'MODULE_PARM_DESC', 'sizeof',
                 'report_show', 'smp_load_acquire', 'sysfs_emit', '__ATTR', 'if', 'for',
                 'remove_report', 'sysfs_remove_file', 'kobject_put', 'q3_buddy_trial_init',
                 'strlen', 'of_machine_is_compatible', 'kobject_create_and_add',
                 'sysfs_create_file', 'ktime_get_ns', 'q3_buddy_fit_acquire',
                 'q3_buddy_fit_release', 'snprintf', 'smp_store_release',
                 'q3_buddy_trial_exit', 'WARN_ON_ONCE'}

harness = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>
#include <errno.h>
#include <sys/types.h>
typedef uint64_t phys_addr_t;
typedef uint64_t u64;
struct page { uint64_t physical; unsigned int id; };
#define PAGE_SHIFT 12
#define MAX_ORDER 11
#define GFP_KERNEL 1U
#define __GFP_NORETRY 2U
#define __GFP_NOWARN 4U
#define THIS_MODULE ((void *)1)
#define __init
#define __exit
#define module_param(a,b,c)
#define module_param_string(a,b,c,d)
#define MODULE_PARM_DESC(a,b)
#define __ATTR(a,b,c,d) { .attr=0, .show=c }
#define smp_load_acquire(p) (*(p))
#define smp_store_release(p,v) (*(p)=(v))
struct kobject { int unused; } object;
struct kobject *kernel_kobj=&object;
struct kobj_attribute { int attr; ssize_t (*show)(struct kobject *,struct kobj_attribute *,char *); };
static struct page pool[7];
static unsigned int allocs, frees, pins, unpins, live, fail_at;
static unsigned int creates, files, removes, destroys, warnings, probes;
static bool pin_fail, duplicate, gap, create_fail, file_fail, machine;
static bool format_fail, format_large, in_init;
static bool freed[7];
static u64 now;
static void probe_reader(void);
static bool try_module_get(void *m) { assert(m==THIS_MODULE && in_init); pins++; return !pin_fail; }
static void module_put(void *m) { assert(m==THIS_MODULE && in_init && !live); unpins++; }
static struct page *alloc_pages(unsigned int flags, unsigned int order) {
    assert(flags==(GFP_KERNEL|__GFP_NORETRY|__GFP_NOWARN) && order==10 && allocs<7);
    probe_reader();
    unsigned int n=allocs++;
    if(n==fail_at) return NULL;
    live++; return duplicate && n==1 ? &pool[0] : &pool[n];
}
static uint64_t page_to_phys(struct page *p) { return p->physical; }
static void __free_pages(struct page *p, unsigned int order) {
    assert(order==10 && !freed[p->id] && live);
    probe_reader(); freed[p->id]=true; live--; frees++;
}
static struct kobject *kobject_create_and_add(const char *name, struct kobject *parent) {
    assert(!strcmp(name,"q3_buddy_trial") && parent==kernel_kobj && !allocs);
    creates++; return create_fail?NULL:&object;
}
static int sysfs_create_file(struct kobject *k, const int *attr) {
    assert(k==&object && attr && !allocs); files++; return file_fail?-ENOMEM:0;
}
static void sysfs_remove_file(struct kobject *k, const int *attr) {
    assert(k==&object && attr); removes++;
}
static void kobject_put(struct kobject *k) { assert(k==&object); destroys++; }
static bool of_machine_is_compatible(const char *name) {
    assert(!strcmp(name,"qcom,anorak") || !strcmp(name,"oculus,eureka")); return machine;
}
static u64 ktime_get_ns(void) { now+=10; return now; }
static int mock_snprintf(char *p, size_t size, const char *fmt, ...) {
    if(format_fail) return -1;
    if(format_large) return size;
    va_list ap; va_start(ap,fmt); int n=vsnprintf(p,size,fmt,ap); va_end(ap); return n;
}
#define snprintf mock_snprintf
static ssize_t sysfs_emit(char *p, const char *fmt, ...) {
    va_list ap; va_start(ap,fmt); int n=vsnprintf(p,4096,fmt,ap); va_end(ap); return n;
}
static bool warn(bool condition) { if(condition) warnings++; return condition; }
#define WARN_ON_ONCE(x) warn(x)
'''
tests = r'''
static void probe_reader(void) {
    char b[4096]; probes++;
    unsigned int before=allocs;
    assert(report_show(&object,&report_attr,b)==-EAGAIN);
    assert(allocs==before);
}
static void reset(void) {
    memset(&allocation,0,sizeof(allocation));
    memset(&trial_record,0,sizeof(trial_record));
    memset(report,0,sizeof(report)); memset(freed,0,sizeof(freed));
    report_ready=false; report_kobj=NULL; run_once=true;
    memset(attempt,'a',32); attempt[32]=0;
    allocs=frees=pins=unpins=live=creates=files=removes=destroys=warnings=probes=0;
    fail_at=99; pin_fail=duplicate=gap=create_fail=file_fail=format_fail=format_large=false;
    machine=true; now=0; in_init=true;
    for(unsigned int i=0;i<7;i++) { pool[i].physical=0x40000000ULL+i*Q3_BUDDY_BLOCK_BYTES; pool[i].id=i; }
}
static void check_report(const char *expected) {
    char b[4096]; assert(report_show(&object,&report_attr,b)>0);
    assert(strstr(b,expected)); assert(strstr(b,"payload_access=0"));
    unsigned int before=allocs; assert(report_show(&object,&report_attr,b)>0); assert(allocs==before);
}
int main(void) {
    reset(); run_once=false; assert(q3_buddy_trial_init()==-EACCES && !creates && !allocs);
    reset(); attempt[31]=0; assert(q3_buddy_trial_init()==-EINVAL && !creates);
    reset(); attempt[0]='A'; assert(q3_buddy_trial_init()==-EINVAL && !creates);
    reset(); machine=false; assert(q3_buddy_trial_init()==-ENODEV && !creates);
    reset(); create_fail=true; assert(q3_buddy_trial_init()==-ENOMEM && !allocs && !pins);
    reset(); file_fail=true; assert(q3_buddy_trial_init()==-ENOMEM && destroys==1 && !allocs);
    reset(); assert(q3_buddy_trial_init()==0);
    assert(allocs==7 && frees==7 && !live && pins==1 && unpins==1 && probes==14);
    check_report("attempted=1 error=0 contiguous=1 released=1 phase=2 held_blocks=0 pinned=0 elapsed_ns=10");
    in_init=false; q3_buddy_trial_exit(); assert(removes==1 && destroys==1 && !warnings);
    for(unsigned int i=0;i<7;i++) {
        reset(); fail_at=i; assert(q3_buddy_trial_init()==0);
        assert(allocs==i+1 && frees==i && !live && unpins==1);
        check_report("attempted=1 error=-12 contiguous=0 released=0 phase=3 held_blocks=0 pinned=0");
        in_init=false; q3_buddy_trial_exit(); assert(removes==1 && destroys==1);
    }
    reset(); pin_fail=true; assert(q3_buddy_trial_init()==0 && !allocs && !frees && !unpins);
    check_report("attempted=1 error=-19 contiguous=0 released=0 phase=3 held_blocks=0 pinned=0");
    reset(); pool[6].physical+=Q3_BUDDY_BLOCK_BYTES; assert(q3_buddy_trial_init()==0);
    assert(allocs==7 && frees==7 && !live);
    check_report("attempted=1 error=-28 contiguous=0 released=0 phase=3 held_blocks=0 pinned=0");
    reset(); duplicate=true; assert(q3_buddy_trial_init()==0 && allocs==2 && !frees && live==2);
    check_report("attempted=1 error=-16 contiguous=0 released=0 phase=4 held_blocks=2 pinned=1");
    in_init=false; q3_buddy_trial_exit(); assert(warnings==1 && !removes && !destroys && !frees);
    for(unsigned int large=0;large<2;large++) {
        reset(); format_fail=!large; format_large=large;
        assert(q3_buddy_trial_init()==-EOVERFLOW && frees==7 && !live && removes==1 && !report_ready);
        reset(); duplicate=true; format_fail=!large; format_large=large;
        assert(q3_buddy_trial_init()==0 && !report_ready && allocation.self_ref);
        assert(!frees && !unpins && !removes && !destroys);
    }
    puts("PASS actual buddy wrapper/core: opt-in, board/token, setup before allocator, read gate, one transaction, seven partial failures, gap/pin/freeze, formatting failure, no release on exit");
    return 0;
}
'''
with tempfile.TemporaryDirectory(prefix='buddy-trial-', dir='/tmp/opencode') as tmp:
    tmp = Path(tmp)
    (tmp / 'test.c').write_text(harness + header + body + trial + tests)
    subprocess.run([os.environ.get('CC', 'cc'), '-std=c11', '-Wall', '-Wextra',
                    '-Werror', '-fsanitize=undefined', '-fno-sanitize-recover=all',
                    str(tmp / 'test.c'), '-o', str(tmp / 'test')], check=True)
    subprocess.run([str(tmp / 'test')], check=True)
