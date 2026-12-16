// SPDX-License-Identifier: GPL-2.0-only
/* One joint geometry trial; no payload, cache maintenance or handoff. */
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
    defined(CONFIG_MODULE_FORCE_LOAD) || defined(CONFIG_MODULE_FORCE_UNLOAD)
#error "Unsupported platform, lifetime configuration or protections"
#endif

static_assert(sizeof(struct reserved_mem) == 56);
static_assert(offsetof(struct reserved_mem, ops) == 24);
static_assert(offsetof(struct reserved_mem, base) == 32);
static_assert(offsetof(struct reserved_mem, size) == 40);
static_assert(offsetof(struct reserved_mem, priv) == 48);

#include "stage.h"
struct fit_record {
	struct cma *area;
	u64 base, size;
	bool identity;
};
#define POOL_BYTES (32ULL << 20)
static struct joint_record allocation;
static struct stream_state observed;
static struct stage_counts counts;
static struct kobject *report_kobj;
static char report[1024];
static bool report_ready;
static bool run_once;
static char attempt[33];
module_param(run_once, bool, 0000);
module_param_string(attempt, attempt, sizeof(attempt), 0000);
MODULE_PARM_DESC(run_once, "Trim5 copy, two SHA256 readbacks with one requested 100 ms wait, clear and verify");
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
	    of_property_read_u64(node, "size", &requested) ||
	    requested != POOL_BYTES)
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
	    (base & (4ULL * 1024 * 1024 - 1)) ||
	    base > (1ULL << 32) - size)
		goto put;
	area = READ_ONCE(dma_contiguous_default_area);
	if (!area || READ_ONCE(rmem->priv) != area)
		goto put;
	name = cma_get_name(area);
	if (!name || strcmp(name, "linux,cma"))
		goto put;
	/* Consistency reobservation, not an independent lifetime pin. */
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

static ssize_t report_show(struct kobject *kobj, struct kobj_attribute *attr,
			   char *buffer)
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

static int __init q3_retain_init(void)
{
	struct fit_record pool = { 0 };
	bool fit = false;
	u64 before;
	unsigned int i;
	int ret, length;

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
	report_kobj = kobject_create_and_add("q3_retain_trial", kernel_kobj);
	if (!report_kobj)
		return -ENOMEM;
	ret = sysfs_create_file(report_kobj, &report_attr.attr);
	if (ret) {
		kobject_put(report_kobj);
		report_kobj = NULL;
		return ret;
	}
	before = ktime_get_ns();
	ret = identify_pool(&pool);
	if (!ret) {
		ret = joint_acquire(&allocation, pool.area, pool.base);
		if (!ret) {
			allocation.request.dtb_file_bytes = 698776;
			ret = stage_trial(&observed, &allocation, &counts);
			/* Do not free pages whose lifetime or identity became uncertain. */
			if (ret) {
				allocation.phase = JOINT_FROZEN;
			} else {
				fit = true;
				memset(&observed, 0, sizeof(observed));
				ret = joint_release(&allocation);
			}
		}
	}
	length = snprintf(report, sizeof(report),
		"schema=1 attempt=%s image_pages=6144 buddy_order=9 buddy_count=2 stage_pages=6237 wait_ms=100\n"
		"identity=%u error=%d stage_ok=%u phase=%u peak=%u held=%u pinned=%u elapsed_ns=%llu\n"
		"checked=%u written=%u verified=%u rechecked=%u cleared=%u zeros=%u\n"
		"wait_ns=%llu line_before=%u line_after=%u\n"
		"handoff=0 cache_publication_proven=0 dma_safety_proven=0 boot_ready=0\n",
		attempt, pool.identity, ret, fit, (unsigned int)allocation.phase,
		allocation.peak, allocation.count, allocation.pinned,
		(unsigned long long)(ktime_get_ns() - before),
		counts.checked, counts.written, counts.verified, counts.rechecked, counts.cleared, counts.zeros,
		(unsigned long long)counts.wait_ns, counts.line_before, counts.line_after);
	if (length < 0 || (size_t)length >= sizeof(report)) {
		if (allocation.count || allocation.pinned || allocation.phase == JOINT_FROZEN)
			return 0;
		remove_report();
		return -EOVERFLOW;
	}
	smp_store_release(&report_ready, true);
	return 0;
}

static void __exit q3_retain_exit(void)
{
	/* Self-reference blocks normal unload with ownership; no forced unload. */
	if (WARN_ON_ONCE(allocation.count || allocation.pinned || allocation.phase == JOINT_FROZEN))
		return;
	remove_report();
}

module_init(q3_retain_init);
module_exit(q3_retain_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Trim5 bounded retention and double readback; no cache maintenance or handoff");
