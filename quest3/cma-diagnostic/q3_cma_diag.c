// SPDX-License-Identifier: GPL-2.0-only
/* One fixed instrumented 28 MiB acquisition/release; no payload or handoff. */
#include <linux/cma.h>
#include <linux/dma-map-ops.h>
#include <linux/errno.h>
#include <linux/gfp.h>
#include <linux/init.h>
#include <linux/kernel.h>
#include <linux/kobject.h>
#include <linux/ktime.h>
#include <linux/mm.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/of_reserved_mem.h>
#include <linux/smp.h>
#include <linux/string.h>
#include <linux/sysfs.h>
#include <asm/memory.h>

#if !defined(CONFIG_ARM64) || !defined(CONFIG_ARM64_4K_PAGES) || \
    !defined(CONFIG_CMA) || !defined(CONFIG_DMA_CMA) || \
    !defined(CONFIG_OF_RESERVED_MEM) || defined(CONFIG_OF_DYNAMIC) || \
    defined(CONFIG_OF_OVERLAY) || !defined(CONFIG_CFI_CLANG) || \
    defined(CONFIG_CFI_PERMISSIVE) || !defined(CONFIG_SHADOW_CALL_STACK) || \
    !defined(CONFIG_LTO_CLANG_FULL) || !defined(CONFIG_MODVERSIONS) || \
    !defined(CONFIG_ARM64_PTR_AUTH) || !defined(CONFIG_ARM64_BTI_KERNEL) || \
    !defined(CONFIG_STACKPROTECTOR_STRONG) || !defined(CONFIG_MODULE_UNLOAD) || \
    defined(CONFIG_MODULE_FORCE_UNLOAD) || !defined(CONFIG_TRACEPOINTS)
#error "Unsupported platform, lifetime configuration or protections"
#endif

#include "observer.h"
static_assert(sizeof(struct reserved_mem) == 56);
static_assert(offsetof(struct reserved_mem, ops) == 24);
static_assert(offsetof(struct reserved_mem, base) == 32);
static_assert(offsetof(struct reserved_mem, size) == 40);
static_assert(offsetof(struct reserved_mem, priv) == 48);

struct fit_record {
	struct cma *area;
	struct page *page;
	u64 base, size;
	u64 alloc_ns, release_ns;
	unsigned int alloc_calls, release_calls;
	int error;
	bool identity, acquired, range_valid, release_ok, held, pinned;
};
#define REQUEST_BYTES 29360128ULL
#define REQUEST_PAGES 7168U
#define BASE_ALIGN_ORDER 9U
#define BASE_ALIGN_BYTES (2ULL * 1024 * 1024)
#define POOL_BYTES (32ULL * 1024 * 1024)
static_assert(REQUEST_BYTES == (u64)REQUEST_PAGES * PAGE_SIZE);
static_assert(BASE_ALIGN_BYTES == (1ULL << (BASE_ALIGN_ORDER + PAGE_SHIFT)));
static_assert(REQUEST_BYTES < POOL_BYTES);
static_assert(REQUEST_PAGES == DIAG_PAGES && BASE_ALIGN_ORDER == DIAG_ALIGN);
static struct fit_record record;
static struct kobject *report_kobj;
static char report[1024];
static bool report_ready;
static bool run_once;
static char attempt[33];
module_param(run_once, bool, 0000);
module_param_string(attempt, attempt, sizeof(attempt), 0000);
MODULE_PARM_DESC(run_once, "One fixed instrumented 7168-page CMA acquire/release");
MODULE_PARM_DESC(attempt, "Required 32-character lowercase hex intent token");

static int identify_pool(struct fit_record *r)
{
	struct device_node *node;
	struct reserved_mem *rmem;
	struct cma *area;
	const char *name;
	u64 requested, base, size;
	int ret = -EINVAL;

	node = of_find_node_by_path("/reserved-memory/linux,cma");
	if (!node)
		return -ENOENT;
	if (!of_device_is_available(node) ||
	    !of_device_is_compatible(node, "shared-dma-pool") ||
	    !of_property_read_bool(node, "reusable") ||
	    !of_property_read_bool(node, "linux,cma-default") ||
	    of_property_read_bool(node, "no-map") ||
	    of_property_read_u64(node, "size", &requested) || requested != POOL_BYTES)
		goto put;
	rmem = of_reserved_mem_lookup(node);
	if (!rmem) {
		ret = -ENOENT;
		goto put;
	}
	base = READ_ONCE(rmem->base);
	size = READ_ONCE(rmem->size);
	if (!rmem->name || strcmp(rmem->name, "linux,cma") ||
	    !READ_ONCE(rmem->ops) || !base || size != POOL_BYTES ||
	    (base & (4ULL * 1024 * 1024 - 1)) || base > (1ULL << 32) - size)
		goto put;
	area = READ_ONCE(dma_contiguous_default_area);
	if (!area || READ_ONCE(rmem->priv) != area)
		goto put;
	name = cma_get_name(area);
	if (!name || strcmp(name, "linux,cma"))
		goto put;
	if (READ_ONCE(dma_contiguous_default_area) != area ||
	    READ_ONCE(rmem->priv) != area) {
		ret = -EAGAIN;
		goto put;
	}
	r->area = area;
	r->base = base;
	r->size = size;
	r->identity = true;
	ret = 0;
put:
	of_node_put(node);
	return ret;
}

static void acquire_release(struct fit_record *r)
{
	u64 before, pa;
	if (!try_module_get(THIS_MODULE)) {
		r->error = -EAGAIN;
		return;
	}
	r->pinned = true;
	observer.target = current;
	smp_store_release(&observer.active, true);
	before = ktime_get_ns();
	r->alloc_calls++;
	r->page = cma_alloc(r->area, REQUEST_PAGES, BASE_ALIGN_ORDER,
			   GFP_KERNEL | __GFP_NORETRY | __GFP_NOWARN);
	r->alloc_ns = ktime_get_ns() - before;
	smp_store_release(&observer.active, false);
	if (!r->page)
		goto unpin;
	r->acquired = true;
	r->held = true;
	pa = page_to_phys(r->page);
	r->range_valid = !(pa & (BASE_ALIGN_BYTES - 1)) &&
			 pa >= r->base && pa - r->base <= r->size - REQUEST_BYTES;
	if (!r->range_valid)
		r->error = -ERANGE;
	before = ktime_get_ns();
	r->release_calls++;
	r->release_ok = cma_release(r->area, r->page, REQUEST_PAGES);
	r->release_ns = ktime_get_ns() - before;
	if (!r->release_ok) {
		r->error = -EIO;
		return;
	}
	r->held = false;
	r->page = NULL;
unpin:
	r->pinned = false;
	module_put(THIS_MODULE);
}

static ssize_t report_show(struct kobject *kobj, struct kobj_attribute *attr, char *buffer)
{
	(void)kobj;
	(void)attr;
	if (!smp_load_acquire(&report_ready))
		return -EAGAIN;
	return sysfs_emit(buffer, "%s", report);
}
static struct kobj_attribute report_attr = __ATTR(report, 0400, report_show, NULL);
static void remove_report(void)
{
	sysfs_remove_file(report_kobj, &report_attr.attr);
	kobject_put(report_kobj);
	report_kobj = NULL;
}

static int __init q3_diag_init(void)
{
	unsigned int i;
	int ret, length, extra;
	if (!run_once)
		return -EACCES;
	if (strlen(attempt) != 32)
		return -EINVAL;
	for (i = 0; i < 32; i++)
		if (!((attempt[i] >= '0' && attempt[i] <= '9') ||
		      (attempt[i] >= 'a' && attempt[i] <= 'f')))
			return -EINVAL;
	if (!of_machine_is_compatible("qcom,anorak") ||
	    !of_machine_is_compatible("oculus,eureka") || PAGE_SHIFT != 12)
		return -ENODEV;
	report_kobj = kobject_create_and_add("q3_cma_diag", kernel_kobj);
	if (!report_kobj)
		return -ENOMEM;
	ret = sysfs_create_file(report_kobj, &report_attr.attr);
	if (ret) {
		kobject_put(report_kobj);
		report_kobj = NULL;
		return ret;
	}
	record.error = identify_pool(&record);
	if (!record.error) {
		observer.setup_error = diag_setup(&observer);
		if (!observer.setup_error)
			acquire_release(&record);
		else
			record.error = -EAGAIN;
	}
	diag_close(&observer);
	length = snprintf(report, sizeof(report),
		"schema=1 attempt=%s bytes=29360128 pages=7168 align_order=9\n"
		"identity=%u error=%d alloc_calls=%u acquired=%u range_valid=%u "
		"release_calls=%u release_ok=%u held=%u pinned=%u "
		"alloc_ns=%llu release_ns=%llu\n"
		"payload_access=0 hard_deadline_proven=0 capacity_32mib_proven=0 "
		"dma_safety_proven=0 cache_publication_proven=0 boot_ready=0\n",
		attempt, record.identity, record.error, record.alloc_calls,
		record.acquired, record.range_valid, record.release_calls,
		record.release_ok, record.held, record.pinned,
		(unsigned long long)record.alloc_ns, (unsigned long long)record.release_ns);
	if (length < 0 || (size_t)length >= sizeof(report))
		goto report_failed;
	extra = diag_format(report + length, sizeof(report) - length, &observer);
	if (extra < 0 || (size_t)extra >= sizeof(report) - length)
		goto report_failed;
	smp_store_release(&report_ready, true);
	return 0;
report_failed:
	if (record.held || observer.pinned)
		return 0;
	remove_report();
	return -EOVERFLOW;
}
static void __exit q3_diag_exit(void)
{
	if (WARN_ON_ONCE(record.held || record.pinned || observer.pinned || observer.mask))
		return;
	remove_report();
}
module_init(q3_diag_init);
module_exit(q3_diag_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("One instrumented fixed 28 MiB CMA trial; no payload or handoff");
