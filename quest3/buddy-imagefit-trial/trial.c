// SPDX-License-Identifier: GPL-2.0-only
/* One fixed adjacent-buddy transaction; immediate release, no payload or jump. */
#include <linux/errno.h>
#include <linux/init.h>
#include <linux/kernel.h>
#include <linux/kobject.h>
#include <linux/ktime.h>
#include <linux/mm.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/smp.h>
#include <linux/string.h>
#include <linux/sysfs.h>
#include "buddy_fit.h"

#if !defined(CONFIG_ARM64) || !defined(CONFIG_ARM64_4K_PAGES) || \
    defined(CONFIG_OF_DYNAMIC) || defined(CONFIG_OF_OVERLAY) || \
    !defined(CONFIG_CFI_CLANG) || defined(CONFIG_CFI_PERMISSIVE) || \
    !defined(CONFIG_SHADOW_CALL_STACK) || !defined(CONFIG_LTO_CLANG_FULL) || \
    !defined(CONFIG_MODVERSIONS) || !defined(CONFIG_ARM64_PTR_AUTH) || \
    !defined(CONFIG_ARM64_BTI_KERNEL) || !defined(CONFIG_STACKPROTECTOR_STRONG) || \
    !defined(CONFIG_MODULE_UNLOAD) || defined(CONFIG_MODULE_FORCE_LOAD) || \
    defined(CONFIG_MODULE_FORCE_UNLOAD) || CONFIG_FORCE_MAX_ZONEORDER != 11
#error "Unsupported platform, lifetime configuration or protections"
#endif

/* Never initdata: uncertainty must retain both handles and ownership record. */
static struct q3_buddy_fit allocation;
static struct {
	u64 elapsed_ns;
	int error;
	bool contiguous, released;
} trial_record;
static struct kobject *report_kobj;
static char report[1024];
static bool report_ready;
static bool run_once;
static char attempt[33];
module_param(run_once, bool, 0000);
module_param_string(attempt, attempt, sizeof(attempt), 0000);
MODULE_PARM_DESC(run_once, "One transaction, at most seven order-10 blocks, immediate release");
MODULE_PARM_DESC(attempt, "Required 32-character lowercase hex intent token");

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

static int __init q3_buddy_trial_init(void)
{
	unsigned int i;
	int ret, length;
	u64 before;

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
	/* No fallible sysfs setup after the first allocation. */
	report_kobj = kobject_create_and_add("q3_buddy_trial", kernel_kobj);
	if (!report_kobj)
		return -ENOMEM;
	ret = sysfs_create_file(report_kobj, &report_attr.attr);
	if (ret) {
		kobject_put(report_kobj);
		report_kobj = NULL;
		return ret;
	}
	/* Only init calls the core: loader retains our execution lifetime here. */
	before = ktime_get_ns();
	trial_record.error = q3_buddy_fit_acquire(&allocation);
	if (!trial_record.error) {
		trial_record.contiguous = true;
		trial_record.error = q3_buddy_fit_release(&allocation);
		trial_record.released = !trial_record.error;
	}
	trial_record.elapsed_ns = ktime_get_ns() - before;
	length = snprintf(report, sizeof(report),
		"schema=1 attempt=%s bytes=29360128 blocks=7 block_order=10\n"
		"attempted=%u error=%d contiguous=%u released=%u phase=%u "
		"held_blocks=%u pinned=%u elapsed_ns=%llu\n"
		"payload_access=0 hard_deadline_proven=0 dma_safety_proven=0 "
		"cache_publication_proven=0 boot_ready=0\n",
		attempt, allocation.attempted, trial_record.error,
		trial_record.contiguous, trial_record.released, allocation.phase,
		allocation.count, allocation.self_ref,
		(unsigned long long)trial_record.elapsed_ns);
	if (length < 0 || (size_t)length >= sizeof(report)) {
		/* Never let init failure discard any residual ownership/self-pin. */
		if (allocation.count || allocation.self_ref)
			return 0;
		remove_report();
		return -EOVERFLOW;
	}
	smp_store_release(&report_ready, true);
	return 0; /* Report availability is not a successful destination grant. */
}

static void __exit q3_buddy_trial_exit(void)
{
	/* Force unload is disabled; no release retry or recovery endpoint. */
	if (WARN_ON_ONCE(allocation.count || allocation.self_ref))
		return;
	remove_report();
}

module_init(q3_buddy_trial_init);
module_exit(q3_buddy_trial_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("One adjacent-buddy Image-fit transaction; no payload or handoff");
