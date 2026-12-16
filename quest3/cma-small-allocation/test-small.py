#!/usr/bin/env python3
"""Actual C bodies under host mocks/UBSan; no kernel preprocessing, build or device."""
import os
from pathlib import Path
import re
import subprocess
import tempfile

here = Path(__file__).resolve().parent
repo = here.parents[1]
source = (here / 'q3_cma_small.c').read_text()
body = source[source.index('struct small_record {'):source.index('module_init(')]
assert 'EXPECTED_MODULE = None' in (repo / 'quest3/cma-identity-query/controller.py').read_text()
assert source.count('= cma_alloc(') == source.count('= cma_release(') == 1
assert '__initdata' not in source and '__initconst' not in source
assert '#define SMALL_PAGES 512U' in source and '#define SMALL_ALIGN 9U' in source
params = re.findall(r'^module_param(?:_string)?\((\w+)', source, re.M)
assert params == ['run_once', 'attempt']
for forbidden in ('__nocfi', 'kallsyms', 'kprobe', 'alloc_contig_range(', 'phys_to_virt(',
                  'alloc_pages(', 'ioremap(', 'memremap(', 'stop_machine(', 'schedule_work(',
                  'msleep(', 'memset(', '__GFP_ZERO', '__GFP_NOFAIL', 'area->', 'page_address('):
    assert forbidden not in source, forbidden
for guard in ('CONFIG_CFI_PERMISSIVE', 'CONFIG_MODULE_FORCE_UNLOAD', 'CONFIG_OF_DYNAMIC',
              'CONFIG_OF_OVERLAY', 'CONFIG_ARM64_PTR_AUTH', 'CONFIG_ARM64_BTI_KERNEL',
              'CONFIG_STACKPROTECTOR_STRONG', 'CONFIG_MODULE_UNLOAD'):
    assert guard in source
show = source[source.index('static ssize_t report_show'):source.index('static struct kobj_attribute')]
assert 'cma_' not in show and 'smp_load_acquire' in show
exit_body = source[source.index('static void __exit'):source.index('module_init(')]
assert 'cma_release(' not in exit_body
assert source.index('READ_ONCE(rmem->priv) != area') < source.index('name = cma_get_name(area)')
allowed_calls = {
    'module_param', 'module_param_string', 'MODULE_PARM_DESC', 'identify_pool',
    'if', 'sizeof', 'READ_ONCE', 'of_find_node_by_path', 'of_device_is_available',
    'of_device_is_compatible', 'of_property_read_bool', 'of_property_read_u64',
    'of_reserved_mem_lookup', 'strcmp', 'cma_get_name', 'of_node_put',
    'acquire_release', 'try_module_get', 'ktime_get_ns', 'cma_alloc',
    'page_to_phys', 'cma_release', 'module_put', 'report_show', 'smp_load_acquire',
    'sysfs_emit', '__ATTR', 'remove_report', 'sysfs_remove_file', 'kobject_put',
    'q3_small_init', 'strlen', 'for', 'of_machine_is_compatible',
    'kobject_create_and_add', 'sysfs_create_file', 'snprintf', 'smp_store_release',
    'q3_small_exit', 'WARN_ON_ONCE', 'POOL_BYTES', 'SMALL_BYTES',
}
# Exclude comments before identifying call tokens; the set is explicit, not
# generated from the implementation to automatically approve new dependencies.
without_comments = re.sub(r'/\*.*?\*/', '', body, flags=re.S)
assert set(re.findall(r'\b([A-Za-z_]\w*)\s*\(', without_comments)) <= allowed_calls

harness = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>
#include <errno.h>
#include <sys/types.h>
typedef uint64_t u64;
#define READ_ONCE(x) (x)
#define __init
#define __exit
#define PAGE_SHIFT 12
#define module_param(a,b,c)
#define module_param_string(a,b,c,d)
#define MODULE_PARM_DESC(a,b)
#define __ATTR(a,b,c,d) { .attr=0, .show=c }
#define smp_load_acquire(p) (*(p))
#define smp_store_release(p,v) (*(p)=(v))
#define GFP_KERNEL 1U
#define __GFP_NORETRY 2U
#define __GFP_NOWARN 4U
struct device_node { int unused; } node;
struct cma { int unused; } pool, other_pool;
struct reserved_mem { const char *name; u64 base,size; void *ops,*priv; } rmem;
struct page { u64 pa; } allocated_page;
struct module { unsigned refs; } self;
#define THIS_MODULE (&self)
struct kobject { int unused; } object;
struct kobject *kernel_kobj=&object;
struct kobj_attribute { int attr; ssize_t (*show)(struct kobject *,struct kobj_attribute *,char *); };
static struct cma *dma_contiguous_default_area;
static bool available,compatible,reusable,default_prop,nomap,property_error,machine;
static bool missing_node,missing_region,create_fail,file_fail,pin_fail,alloc_null,release_fail;
static bool change_default,change_priv,format_negative,format_large;
static const char *pool_name;
static u64 requested,clock_ns;
static unsigned lookups,names,of_puts,creates,destroys,removes,files;
static unsigned allocs,releases,pins,unpins,warnings,read_probes,pa_reads;
static void probe_read(void);
static bool warn_once(bool condition) { if(condition) warnings++;return condition; }
#define WARN_ON_ONCE(x) warn_once(x)
static struct device_node *of_find_node_by_path(const char *p) {
    assert(!strcmp(p,"/reserved-memory/linux,cma"));return missing_node?NULL:&node;
}
static bool of_device_is_available(struct device_node *n) { assert(n==&node);return available; }
static bool of_device_is_compatible(struct device_node *n,const char *s) {
    assert(n==&node && !strcmp(s,"shared-dma-pool"));return compatible;
}
static bool of_property_read_bool(struct device_node *n,const char *s) {
    assert(n==&node);
    if(!strcmp(s,"reusable"))return reusable;
    if(!strcmp(s,"linux,cma-default"))return default_prop;
    assert(!strcmp(s,"no-map"));return nomap;
}
static int of_property_read_u64(struct device_node *n,const char *s,u64 *v) {
    assert(n==&node && !strcmp(s,"size"));*v=requested;return property_error?-EINVAL:0;
}
static struct reserved_mem *of_reserved_mem_lookup(struct device_node *n) {
    assert(n==&node);lookups++;return missing_region?NULL:&rmem;
}
static void of_node_put(struct device_node *n) { assert(n==&node);of_puts++; }
static const char *cma_get_name(const struct cma *a) {
    assert(a==&pool && rmem.priv==a);names++;
    if(change_default)dma_contiguous_default_area=&other_pool;
    if(change_priv)rmem.priv=&other_pool;
    return pool_name;
}
static bool of_machine_is_compatible(const char *s) {
    assert(!strcmp(s,"qcom,anorak") || !strcmp(s,"oculus,eureka"));return machine;
}
static struct kobject *kobject_create_and_add(const char *s,struct kobject *p) {
    assert(!strcmp(s,"q3_cma_small") && p==kernel_kobj);creates++;return create_fail?NULL:&object;
}
static void kobject_put(struct kobject *p) { assert(p==&object);destroys++; }
static int sysfs_create_file(struct kobject *p,const int *a) {
    assert(p==&object && a);if(file_fail)return -ENOMEM;files++;return 0;
}
static void sysfs_remove_file(struct kobject *p,const int *a) {
    assert(p==&object && a && files==1);files--;removes++;
}
static bool try_module_get(struct module *m) {
    assert(m==&self && self.refs==1 && files==1);pins++;
    if(pin_fail)return false;
    self.refs++;return true;
}
static void module_put(struct module *m) {
    assert(m==&self && self.refs==2);self.refs--;unpins++;
}
static u64 ktime_get_ns(void) { clock_ns+=10;return clock_ns; }
static struct page *cma_alloc(struct cma *a,size_t count,unsigned align,unsigned gfp) {
    assert(a==&pool && count==512 && align==9 && gfp==7);
    assert(self.refs==2 && files==1 && names==1 && of_puts==1);
    assert(allocs==0);allocs++;probe_read();return alloc_null?NULL:&allocated_page;
}
static u64 page_to_phys(struct page *p) {
    assert(p==&allocated_page && allocs==1 && self.refs==2);pa_reads++;return p->pa;
}
static bool cma_release(struct cma *a,const struct page *p,unsigned count) {
    assert(a==&pool && p==&allocated_page && count==512);
    assert(self.refs==2 && allocs==1 && releases==0);releases++;probe_read();return !release_fail;
}
static int mock_snprintf(char *buffer,size_t size,const char *fmt,...)
    __attribute__((format(printf,3,4)));
static int mock_snprintf(char *buffer,size_t size,const char *fmt,...) {
    if(format_negative)return -1;
    if(format_large)return (int)size;
    va_list ap;va_start(ap,fmt);int n=vsnprintf(buffer,size,fmt,ap);va_end(ap);return n;
}
#define snprintf mock_snprintf
static int sysfs_emit(char *buffer,const char *fmt,const char *s) {
    return mock_snprintf(buffer,4096,fmt,s);
}
'''

tests = r'''
static void probe_read(void) {
    char out[4096]="unchanged";
    assert(report_show(NULL,NULL,out)==-EAGAIN && !strcmp(out,"unchanged"));read_probes++;
}
static void reset(void) {
    record=(struct small_record){0};report_kobj=NULL;report_ready=false;
    report[0]=0;run_once=true;strcpy(attempt,"0123456789abcdef0123456789abcdef");
    available=compatible=reusable=default_prop=machine=true;
    missing_node=missing_region=create_fail=file_fail=pin_fail=alloc_null=release_fail=false;
    nomap=property_error=change_default=change_priv=format_negative=format_large=false;
    lookups=names=of_puts=creates=destroys=removes=files=0;
    allocs=releases=pins=unpins=warnings=read_probes=pa_reads=0;clock_ns=0;
    requested=32ULL*1024*1024;pool_name="linux,cma";self.refs=1;
    rmem=(struct reserved_mem){"linux,cma",0x40000000ULL,requested,&object,&pool};
    dma_contiguous_default_area=&pool;allocated_page.pa=rmem.base;
}
/* Mock normal module loader: a self-reference blocks entry into exit. */
static int normal_unload(void) {
    if(self.refs!=1)return -EBUSY;
    q3_small_exit();return 0;
}
static void report_only(void) {
    char out[4096];unsigned a=allocs,b=releases,n=names;
    assert(report_ready && report_show(NULL,NULL,out)>0 && !strcmp(out,report));
    assert(report_show(NULL,NULL,out)>0 && allocs==a && releases==b && names==n);
    assert(strstr(out,"payload_access=0") && strstr(out,"capacity_32mib_proven=0"));
}
static void identity_refused(int accessors) {
    assert(q3_small_init()==0 && !record.identity && record.error<0);
    assert(!allocs && !releases && !pins && names==(unsigned)accessors);
    assert(of_puts==!missing_node && self.refs==1);report_only();
    assert(!normal_unload() && removes==1 && destroys==1);
}
int main(void) {
    assert(!run_once && q3_small_init()==-EACCES && !creates && !allocs);
    reset();run_once=false;assert(q3_small_init()==-EACCES && !creates && !allocs);
    reset();attempt[0]=0;assert(q3_small_init()==-EINVAL && !creates);
    reset();attempt[0]='G';assert(q3_small_init()==-EINVAL && !creates);
    reset();attempt[31]=0;assert(q3_small_init()==-EINVAL && !creates);
    reset();machine=false;assert(q3_small_init()==-ENODEV && !creates);
    reset();create_fail=true;assert(q3_small_init()==-ENOMEM && !lookups && !pins && !destroys);
    reset();file_fail=true;assert(q3_small_init()==-ENOMEM && destroys==1 && !removes && !pins);
    reset();missing_node=true;identity_refused(0);
    reset();missing_region=true;identity_refused(0);
    reset();available=false;identity_refused(0);
    reset();compatible=false;identity_refused(0);
    reset();reusable=false;identity_refused(0);
    reset();default_prop=false;identity_refused(0);
    reset();nomap=true;identity_refused(0);
    reset();property_error=true;identity_refused(0);
    reset();requested=1;identity_refused(0);
    reset();rmem.name=NULL;identity_refused(0);
    reset();rmem.name="linux,cma-extra";identity_refused(0);
    reset();rmem.ops=NULL;identity_refused(0);
    reset();rmem.size=1;identity_refused(0);
    reset();rmem.base=0;identity_refused(0);
    reset();rmem.base++;identity_refused(0);
    reset();rmem.base=(1ULL<<32)-4*1024*1024;identity_refused(0);
    reset();rmem.base=UINT64_MAX-4*1024*1024+1;identity_refused(0);
    reset();dma_contiguous_default_area=NULL;identity_refused(0);
    reset();rmem.priv=NULL;identity_refused(0);
    reset();rmem.priv=&other_pool;identity_refused(0);
    reset();pool_name=NULL;identity_refused(1);
    reset();pool_name="linux,cma-extra";identity_refused(1);
    reset();change_default=true;identity_refused(1);
    reset();change_priv=true;identity_refused(1);
    reset();pin_fail=true;assert(!q3_small_init() && record.error==-EAGAIN && !allocs && !unpins);
    report_only();assert(!normal_unload());
    reset();alloc_null=true;assert(!q3_small_init());
    assert(record.identity && !record.acquired && record.error==0 && allocs==1 && !releases);
    assert(!record.held && !record.pinned && self.refs==1 && unpins==1 && !pa_reads);
    report_only();assert(!normal_unload());
    reset();assert(!q3_small_init());
    assert(record.acquired && record.range_valid && record.release_ok && !record.error);
    assert(allocs==1 && releases==1 && pins==1 && unpins==1 && self.refs==1);
    assert(!record.page && !record.held && !record.pinned && read_probes==2);
    assert(record.alloc_ns==10 && record.release_ns==10);report_only();assert(!normal_unload());
    reset();allocated_page.pa=rmem.base+rmem.size-SMALL_BYTES;
    assert(!q3_small_init() && record.range_valid && record.release_ok);assert(!normal_unload());
    reset();rmem.base=(1ULL<<32)-POOL_BYTES;allocated_page.pa=rmem.base;
    assert(!q3_small_init() && record.range_valid && record.release_ok);assert(!normal_unload());
    const u64 invalid[]={0,0x3fe00000ULL,0x40001000ULL,0x42000000ULL,UINT64_MAX};
    for(unsigned i=0;i<sizeof(invalid)/sizeof(invalid[0]);i++){
        reset();allocated_page.pa=invalid[i];assert(!q3_small_init());
        assert(!record.range_valid && record.error==-ERANGE && record.release_ok);
        assert(allocs==1 && releases==1 && !record.held && self.refs==1);assert(!normal_unload());
    }
    reset();release_fail=true;assert(!q3_small_init());
    assert(record.error==-EIO && record.held && record.pinned && record.page==&allocated_page);
    assert(record.area==&pool && self.refs==2 && !unpins && releases==1);
    report_only();assert(normal_unload()==-EBUSY && !removes && !destroys);
    q3_small_exit();assert(warnings==1 && files==1 && releases==1); /* exit cannot veto force */
    for(unsigned mode=0;mode<2;mode++){
        reset();missing_node=true;format_negative=!mode;format_large=mode;
        assert(q3_small_init()==-EOVERFLOW && !allocs && !pins && !releases);
        assert(removes==1 && destroys==1);
        reset();format_negative=!mode;format_large=mode;
        assert(q3_small_init()==-EOVERFLOW && !record.held && self.refs==1);
        assert(releases==1 && removes==1 && destroys==1 && !report_ready);
        reset();release_fail=true;format_negative=!mode;format_large=mode;
        assert(!q3_small_init() && record.held && record.pinned && !report_ready);
        assert(self.refs==2 && files==1 && !removes && !destroys && releases==1);
        probe_read();assert(normal_unload()==-EBUSY);
    }
    reset();allocated_page.pa=0;release_fail=true;assert(!q3_small_init());
    assert(record.held && record.error==-EIO && !record.range_valid && releases==1 && self.refs==2);
    puts("PASS actual small-allocation C bodies: opt-in/identity/setup, fixed count/align/GFP, NULL, bounds, immediate release, residual self-pin, report failures and immutable reads; host mocks only");
}
'''

temporary_root = repo / 'private-diagnostics' / 'host-test-tmp'
temporary_root.mkdir(mode=0o700, parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(prefix='cma-small-', dir=temporary_root) as temporary:
    root = Path(temporary)
    (root / 'test.c').write_text(harness + body + tests)
    subprocess.run([os.environ.get('CC', 'cc'), '-std=gnu11', '-Wall', '-Wextra', '-Werror',
                    '-fsanitize=undefined', '-fno-sanitize-recover=all',
                    str(root / 'test.c'), '-o', str(root / 'test')],
                   check=True, timeout=60)
    subprocess.run([str(root / 'test')], check=True, timeout=10)
