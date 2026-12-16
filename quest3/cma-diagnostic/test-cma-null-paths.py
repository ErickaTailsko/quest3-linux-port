#!/usr/bin/env python3
"""Actual cma_alloc C body under host mocks; source-specific NULL-path evidence."""
import os
from pathlib import Path
import subprocess
import tempfile

here = Path(__file__).resolve().parent
repo = here.parents[1]
source = (repo / '.work/kernel/mm/cma.c').read_text()
start = source.index('struct page *cma_alloc(')
end = source.index('EXPORT_SYMBOL_GPL(cma_alloc);', start)
body = source[start:end]
harness = r'''
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef unsigned gfp_t;
typedef int64_t s64;
#define __GFP_NORETRY 2U
#define __GFP_NOWARN 4U
#define MIGRATE_CMA 1
#define CMA_ALLOC_SUCCESS 1
#define CMA_ALLOC_FAIL 2
#define ACR_ERR_ISOLATE 1U
#define ACR_ERR_MIGRATE 2U
#define ACR_ERR_TEST 4U
struct page { int unused; } dummy_page;
struct cma { unsigned long count,*bitmap,base_pfn; unsigned order_per_bit; const char *name; int lock; };
struct acr_info { unsigned long nr_migrated,nr_reclaimed,nr_mapped,failed_pfn; unsigned err; };
struct cma_alloc_info { unsigned long nr_migrated,nr_reclaimed,nr_mapped; unsigned nr_isolate_fail,nr_migrate_fail,nr_test_fail; };
static int cma_mutex;
static unsigned starts,busies,finishes,infos,acrs,lookups;
static bool bitmap_candidate;
static int acr_ret;
static unsigned acr_flags;
static struct cma_alloc_info captured;
static unsigned long cma_bitmap_aligned_mask(struct cma *c,unsigned align) {
    assert(c->order_per_bit==0);return (1UL<<align)-1;
}
static unsigned long cma_bitmap_aligned_offset(struct cma *c,unsigned align) {
    return c->base_pfn & ((1UL<<align)-1);
}
static unsigned long cma_bitmap_maxno(struct cma *c) {return c->count;}
static unsigned long cma_bitmap_pages_to_bits(struct cma *c,size_t n) {
    assert(c->order_per_bit==0);return n;
}
static void mutex_lock(int *p){(void)p;}
static void mutex_unlock(int *p){(void)p;}
static unsigned long bitmap_find_next_zero_area_off(unsigned long *b,unsigned long max,
        unsigned long from,unsigned long count,unsigned long mask,unsigned long offset) {
    assert(b && count==7168 && mask==511 && offset==0);lookups++;
    return bitmap_candidate && !from ? 0 : max;
}
static void bitmap_set(unsigned long *b,unsigned long start,unsigned long n) {
    assert(b && start==0 && n==7168);
}
static void cma_clear_bitmap(struct cma *c,unsigned long pfn,unsigned count) {
    assert(pfn==c->base_pfn && count==7168);
}
static void lru_cache_disable(void){}
static void lru_cache_enable(void){}
static bool fatal_signal_pending(int task){(void)task;return false;}
#define current 1
static int alloc_contig_range(unsigned long lo,unsigned long hi,unsigned type,
        gfp_t gfp,struct acr_info *info) {
    assert(hi-lo==7168 && type==MIGRATE_CMA && (gfp&__GFP_NORETRY));
    acrs++;info->err=acr_flags;return acr_ret;
}
static unsigned long pfn_max_align_up(unsigned long p){return (p+1023)&~1023UL;}
static void schedule_timeout_killable(unsigned t){(void)t;assert(!"no timed retry in this profile");}
static unsigned msecs_to_jiffies(unsigned t){return t;}
static struct page *pfn_to_page(unsigned long p){(void)p;return &dummy_page;}
static struct page *nth_page(struct page *p,size_t n){(void)n;return p;}
static void page_kasan_tag_reset(struct page *p){(void)p;}
static void cma_debug_show_areas(struct cma *c){(void)c;}
#define pr_debug(...) ((void)0)
#define pr_err(...) ((void)0)
#define trace_android_vh_cma_alloc_start(p) (*(p)=0)
#define trace_android_vh_cma_alloc_finish(...) ((void)0)
#define trace_cma_alloc_start(...) (starts++)
#define trace_cma_alloc_busy_retry(...) (busies++)
#define trace_cma_alloc_finish(...) (finishes++)
#define trace_cma_alloc_info(name,page,count,align,info) (infos++,captured=*(info))
#define count_vm_event(...) ((void)0)
#define cma_sysfs_account_success_pages(...) ((void)0)
#define cma_sysfs_account_fail_pages(...) ((void)0)
'''
tests = r'''
static unsigned long bitmap;
static struct cma pool={8192,&bitmap,0x40000,0,"linux,cma",0};
static void reset(void) {
    starts=busies=finishes=infos=acrs=lookups=0;
    captured=(struct cma_alloc_info){0};bitmap_candidate=false;acr_ret=0;acr_flags=0;
}
static bool matches_real_capture(struct page *p) {
    return !p && starts==1 && finishes==1 && infos==1 && !busies &&
        !captured.nr_migrated && !captured.nr_reclaimed && !captured.nr_mapped &&
        !captured.nr_isolate_fail && !captured.nr_migrate_fail && !captured.nr_test_fail;
}
int main(void) {
    reset();struct page *p=cma_alloc(&pool,7168,9,__GFP_NORETRY|__GFP_NOWARN);
    assert(matches_real_capture(p) && lookups==1 && acrs==0);
    /* The reviewed ACR source tags all non-EBUSY errors at their failure
       stages. Untagged isolate_freepages failure returns EBUSY. */
    const struct {int ret;unsigned flags;} paths[]={
        {0,0},{-EBUSY,ACR_ERR_ISOLATE},{-EINVAL,ACR_ERR_ISOLATE},
        {-ENOMEM,ACR_ERR_ISOLATE},{-EINTR,ACR_ERR_ISOLATE},
        {-EBUSY,ACR_ERR_MIGRATE},{-ENOMEM,ACR_ERR_MIGRATE},
        {-EINTR,ACR_ERR_MIGRATE},{-EAGAIN,ACR_ERR_MIGRATE},
        {-EBUSY,ACR_ERR_TEST},{-EBUSY,0}
    };
    for(unsigned i=0;i<sizeof(paths)/sizeof(paths[0]);i++){
        reset();bitmap_candidate=true;acr_ret=paths[i].ret;acr_flags=paths[i].flags;
        p=cma_alloc(&pool,7168,9,__GFP_NORETRY|__GFP_NOWARN);
        assert(acrs==1 && !matches_real_capture(p));
    }
    reset();assert(!cma_alloc(NULL,7168,9,__GFP_NORETRY|__GFP_NOWARN));
    assert(!starts && !finishes && !infos);
    reset();pool.count=512;p=cma_alloc(&pool,7168,9,__GFP_NORETRY|__GFP_NOWARN);
    assert(!p && starts==1 && !finishes && !infos);pool.count=8192;
    /* Counterexample: an untagged non-EBUSY ACR return WOULD alias the
       capture. This is why the conclusion needs the ACR source audit,
       not just zero counters or this mocked allocator test. */
    reset();bitmap_candidate=true;acr_ret=-ENOMEM;acr_flags=0;
    p=cma_alloc(&pool,7168,9,__GFP_NORETRY|__GFP_NOWARN);
    assert(matches_real_capture(p) && acrs==1);
    puts("PASS actual cma_alloc NULL paths: real trace tuple matches no bitmap candidate; source-allowed ACR failures/success and early exits excluded; unsupported untagged errno counterexample retained");
}
'''
root = repo / 'private-diagnostics/host-test-tmp'
root.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(prefix='cma-null-paths-', dir=root) as temporary:
    p = Path(temporary)
    (p / 'test.c').write_text(harness + body + tests)
    subprocess.run([os.environ.get('CC', 'cc'), '-std=gnu11', '-Wall', '-Wextra', '-Werror',
                    '-fsanitize=undefined', '-fno-sanitize-recover=all',
                    str(p / 'test.c'), '-o', str(p / 'test')], check=True, timeout=60)
    subprocess.run([str(p / 'test')], check=True, timeout=10)
