#!/usr/bin/env python3
"""Actual allocator core C under host doubles and UBSan, not a target grant."""
import os
from pathlib import Path
import re
import subprocess
import tempfile

here = Path(__file__).resolve().parent
source = (here / 'buddy_fit.c').read_text()
header = (here / 'buddy_fit.h').read_text()
assert 'module_init(' not in source
assert source.count('= alloc_pages(') == 1
assert source.count('__free_pages(') == 1
for forbidden in ('__nocfi', 'kallsyms', 'kprobe', 'alloc_contig_range(',
                  'cma_alloc(', 'phys_to_virt(', 'page_address(', 'memcpy(',
                  'memset(', '__GFP_ZERO', '__GFP_NOFAIL', 'schedule_work('):
    assert forbidden not in source, forbidden
calls = set(re.findall(r'\b([A-Za-z_]\w*)\s*\(',
                       re.sub(r'/\*.*?\*/', '', source, flags=re.S)))
assert calls <= {'q3_buddy_geometry', 'q3_buddy_fit_acquire',
                 'q3_buddy_fit_release', 'if', 'for', 'while', 'alloc_pages',
                 'page_to_phys', '__free_pages', 'try_module_get', 'module_put'}
header = re.sub(r'^#include.*\n', '', header, flags=re.M)
body = source[source.index('static int q3_buddy_geometry'):]
harness = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
typedef uint64_t phys_addr_t;
struct page { uint64_t physical; unsigned int id; };
#define PAGE_SHIFT 12
#define MAX_ORDER 11
#define GFP_KERNEL 1U
#define __GFP_NORETRY 2U
#define __GFP_NOWARN 4U
#define THIS_MODULE ((void *)1)
static struct page pool[7];
static unsigned int allocs, frees, pins, unpins, live, fail_at;
static bool pin_fail, duplicate_handle;
static bool freed[7];
static bool try_module_get(void *module) {
    assert(module==THIS_MODULE); pins++; return !pin_fail;
}
static void module_put(void *module) {
    assert(module==THIS_MODULE); assert(!live); unpins++;
}
static struct page *alloc_pages(unsigned int flags, unsigned int order) {
    assert(flags==(GFP_KERNEL|__GFP_NORETRY|__GFP_NOWARN));
    assert(order==10 && allocs<7);
    unsigned int n=allocs++;
    if(n==fail_at) return NULL;
    live++;
    if(n==1 && duplicate_handle) return &pool[0];
    return &pool[n];
}
static uint64_t page_to_phys(struct page *p) { return p->physical; }
static void __free_pages(struct page *p, unsigned int order) {
    assert(order==10 && p>=pool && p<pool+7);
    assert(!freed[p->id]); freed[p->id]=true; frees++; assert(live); live--;
}
'''
tests = r'''
static void reset(void) {
    allocs=frees=pins=unpins=live=0; fail_at=99;
    pin_fail=duplicate_handle=false;
    memset(freed,0,sizeof(freed));
    for(unsigned int i=0;i<7;i++) {
        pool[i].physical=0x40000000ULL+(uint64_t)i*Q3_BUDDY_BLOCK_BYTES;
        pool[i].id=i;
    }
}
static void expect_rejected(unsigned int expected_calls, unsigned int expected_frees) {
    struct q3_buddy_fit f={0};
    assert(q3_buddy_fit_acquire(&f)<0);
    assert(f.phase==Q3_BUDDY_REFUSED && !f.self_ref && !f.count);
    assert(allocs==expected_calls && frees==expected_frees && !live);
    assert(q3_buddy_fit_acquire(&f)==-EINVAL);
    assert(q3_buddy_fit_release(&f)==-EINVAL);
}
int main(void) {
    reset();
    struct q3_buddy_fit f={0};
    assert(q3_buddy_fit_acquire(&f)==0);
    assert(f.phase==Q3_BUDDY_HELD && f.self_ref && f.count==7);
    assert(f.base==0x40000000 && f.base_page==&pool[0]);
    assert(allocs==7 && !frees && live==7 && pins==1 && !unpins);
    assert(q3_buddy_fit_acquire(&f)==-EINVAL);
    assert(q3_buddy_fit_release(&f)==0);
    assert(f.phase==Q3_BUDDY_RELEASED && !f.self_ref && !f.count && !f.base_page);
    assert(frees==7 && unpins==1 && !live);
    assert(q3_buddy_fit_release(&f)==-EINVAL);
    assert(q3_buddy_fit_acquire(&f)==-EINVAL);
    /* All 7! return orders: same contiguous union, original handles freed once. */
    unsigned int permutations=0;
    for(unsigned int a=0;a<7;a++) for(unsigned int b=0;b<7;b++) if(b!=a)
    for(unsigned int c=0;c<7;c++) if(c!=a&&c!=b)
    for(unsigned int d=0;d<7;d++) if(d!=a&&d!=b&&d!=c)
    for(unsigned int e=0;e<7;e++) if(e!=a&&e!=b&&e!=c&&e!=d)
    for(unsigned int g=0;g<7;g++) if(g!=a&&g!=b&&g!=c&&g!=d&&g!=e)
    for(unsigned int h=0;h<7;h++) if(h!=a&&h!=b&&h!=c&&h!=d&&h!=e&&h!=g) {
        unsigned int order[7]={a,b,c,d,e,g,h};
        reset(); struct q3_buddy_fit p={0};
        for(unsigned int i=0;i<7;i++) pool[i].physical=0x40000000ULL+order[i]*Q3_BUDDY_BLOCK_BYTES;
        assert(q3_buddy_fit_acquire(&p)==0 && p.base==0x40000000);
        assert(q3_buddy_fit_release(&p)==0 && frees==7 && !live);
        permutations++;
    }
    assert(permutations==5040);
    for(unsigned int i=0;i<7;i++) { reset(); fail_at=i; expect_rejected(i+1,i); }
    reset(); pin_fail=true; expect_rejected(0,0); assert(!unpins);
    /* Each gap/unaligned block is refused, then released by original handles. */
    for(unsigned int i=0;i<7;i++) {
        reset(); pool[i].physical=0x80000000; expect_rejected(7,7);
        reset(); pool[i].physical++; expect_rejected(7,7);
    }
    reset(); pool[6].physical=UINT64_MAX-(Q3_BUDDY_BLOCK_BYTES-1);
    expect_rejected(7,7);
    reset();
    for(unsigned int i=0;i<7;i++)
        pool[i].physical=UINT64_MAX-Q3_BUDDY_TOTAL_BYTES+1+i*Q3_BUDDY_BLOCK_BYTES;
    expect_rejected(7,7); /* contiguous, but end-exclusive overflows */
    reset(); duplicate_handle=true; f=(struct q3_buddy_fit){0};
    assert(q3_buddy_fit_acquire(&f)==-EBUSY);
    assert(f.phase==Q3_BUDDY_FROZEN && f.self_ref && live==2 && !frees && !unpins);
    assert(q3_buddy_fit_release(&f)==-EINVAL && q3_buddy_fit_acquire(&f)==-EINVAL);
    reset(); pool[1].physical=pool[0].physical; f=(struct q3_buddy_fit){0};
    assert(q3_buddy_fit_acquire(&f)==-EBUSY && f.phase==Q3_BUDDY_FROZEN && !frees);
    /* Whole-list validation before first release; no partial freeing on damage. */
    reset(); f=(struct q3_buddy_fit){0}; assert(q3_buddy_fit_acquire(&f)==0);
    f.pages[6]=NULL;
    assert(q3_buddy_fit_release(&f)==-EBUSY && !frees && !unpins && f.self_ref);
    reset(); f=(struct q3_buddy_fit){0}; f.count=8;
    assert(q3_buddy_fit_acquire(&f)==-EINVAL && !allocs && !pins);
    assert(q3_buddy_fit_acquire(NULL)==-EINVAL && q3_buddy_fit_release(NULL)==-EINVAL);
    puts("PASS actual buddy core: 5040 permutations, fixed seven grants, partial failure, gaps, overflow, original-handle release, no retry, uncertainty freezes");
    return 0;
}
'''
with tempfile.TemporaryDirectory(prefix='buddy-fit-', dir='/tmp/opencode') as tmp:
    tmp = Path(tmp)
    (tmp / 'test.c').write_text(harness + header + body + tests)
    compiler = os.environ.get('CC', 'cc')
    subprocess.run([compiler, '-std=c11', '-Wall', '-Wextra', '-Werror',
                    '-fsanitize=undefined', '-fno-sanitize-recover=all',
                    str(tmp / 'test.c'), '-o', str(tmp / 'test')], check=True)
    subprocess.run([str(tmp / 'test')], check=True)
    for macro, value in [('PAGE_SHIFT', 16), ('MAX_ORDER', 14)]:
        wrong_profile = harness.replace('#define ' + macro + ' ' +
                                        ('12' if macro == 'PAGE_SHIFT' else '11'),
                                        '#define ' + macro + ' ' + str(value))
        profile_test = r'''
int main(void) {
    struct q3_buddy_fit f={0};
    assert(q3_buddy_fit_acquire(&f)==-EOPNOTSUPP);
    assert(!allocs && !pins && !f.attempted && !f.self_ref);
    return 0;
}
'''
        (tmp / 'profile.c').write_text(wrong_profile + header + body + profile_test)
        subprocess.run([compiler, '-std=c11', '-Wall', '-Wextra', '-Werror',
                        '-fsanitize=undefined', '-fno-sanitize-recover=all',
                        str(tmp / 'profile.c'), '-o', str(tmp / 'profile')], check=True)
        subprocess.run([str(tmp / 'profile')], check=True)
