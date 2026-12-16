/* SPDX-License-Identifier: GPL-2.0-only */
/* Exact-source native trace observer. No registration/allocator in callbacks. */
#include <linux/interrupt.h>
#include <linux/sched.h>
#include <linux/tracepoint.h>
#include <trace/events/cma.h>

#define DIAG_PAGES 7168U
#define DIAG_ALIGN 9U
#define DIAG_EVENTS 64U
enum { D_START, D_BUSY, D_FINISH, D_INFO, D_NR };
struct diag_observer {
	struct tracepoint *tp[D_NR];
	unsigned int found[D_NR], mask, events, phase, busy;
	unsigned long migrated, reclaimed, mapped;
	unsigned int isolate_fail, migrate_fail, test_fail;
	struct task_struct *target;
	int setup_error, detach_error;
	bool active, bad, finish_page, info_page, ever, drained, pinned;
};
static struct diag_observer observer;
static const char *const diag_names[D_NR] = {
	"cma_alloc_start", "cma_alloc_busy_retry",
	"cma_alloc_finish", "cma_alloc_info"
};
static_assert(sizeof(struct cma_alloc_info) == 40);
static_assert(offsetof(struct cma_alloc_info, nr_isolate_fail) == 24);
static_assert(offsetof(struct cma_alloc_info, nr_migrate_fail) == 28);
static_assert(offsetof(struct cma_alloc_info, nr_test_fail) == 32);

static bool diag_accept(struct diag_observer *d, const char *name,
			unsigned int count, unsigned int align)
{
	if (!smp_load_acquire(&d->active) || current != READ_ONCE(d->target))
		return false;
	if (in_interrupt()) {
		WRITE_ONCE(d->bad, true);
		return false;
	}
	if (READ_ONCE(d->bad))
		return false;
	if (!name || strcmp(name, "linux,cma") ||
	    count != DIAG_PAGES || align != DIAG_ALIGN ||
	    d->events >= DIAG_EVENTS) {
		WRITE_ONCE(d->bad, true);
		return false;
	}
	d->events++;
	return true;
}

static void diag_start(void *data, const char *name,
		       unsigned int count, unsigned int align)
{
	struct diag_observer *d = data;
	if (!diag_accept(d, name, count, align))
		return;
	if (d->phase != 0)
		WRITE_ONCE(d->bad, true);
	else
		d->phase = 1;
}

static void diag_busy(void *data, const char *name, unsigned long pfn,
		      const struct page *page, unsigned int count, unsigned int align)
{
	struct diag_observer *d = data;
	(void)pfn;
	if (!diag_accept(d, name, count, align))
		return;
	if (d->phase != 1 || page)
		WRITE_ONCE(d->bad, true);
	else
		d->busy++;
}

static void diag_finish(void *data, const char *name, unsigned long pfn,
			const struct page *page, unsigned int count, unsigned int align)
{
	struct diag_observer *d = data;
	(void)pfn;
	if (!diag_accept(d, name, count, align))
		return;
	if (d->phase != 1) {
		WRITE_ONCE(d->bad, true);
		return;
	}
	d->finish_page = !!page;
	d->phase = 2;
}

static void diag_info(void *data, const char *name, const struct page *page,
		      unsigned int count, unsigned int align, struct cma_alloc_info *info)
{
	struct diag_observer *d = data;
	if (!diag_accept(d, name, count, align))
		return;
	if (d->phase != 2 || !info || !!page != d->finish_page) {
		WRITE_ONCE(d->bad, true);
		return;
	}
	d->info_page = !!page;
	d->migrated = info->nr_migrated;
	d->reclaimed = info->nr_reclaimed;
	d->mapped = info->nr_mapped;
	d->isolate_fail = info->nr_isolate_fail;
	d->migrate_fail = info->nr_migrate_fail;
	d->test_fail = info->nr_test_fail;
	d->phase = 3;
}

static void diag_find(struct tracepoint *tp, void *data)
{
	struct diag_observer *d = data;
	unsigned int i;
	for (i = 0; i < D_NR; i++) {
		if (!strcmp(tp->name, diag_names[i])) {
			if (d->found[i] < 2)
				d->found[i]++;
			d->tp[i] = tp;
		}
	}
}

static void *diag_probe(unsigned int index)
{
	/* Header-generated type checks precede the API's documented void* cast. */
	check_trace_callback_type_cma_alloc_start(diag_start);
	check_trace_callback_type_cma_alloc_busy_retry(diag_busy);
	check_trace_callback_type_cma_alloc_finish(diag_finish);
	check_trace_callback_type_cma_alloc_info(diag_info);
	switch (index) {
	case D_START: return (void *)diag_start;
	case D_BUSY: return (void *)diag_busy;
	case D_FINISH: return (void *)diag_finish;
	default: return (void *)diag_info;
	}
}

static int diag_setup(struct diag_observer *d)
{
	unsigned int i;
	int ret;
	for_each_kernel_tracepoint(diag_find, d);
	for (i = 0; i < D_NR; i++)
		if (d->found[i] != 1)
			return -ENOENT;
	if (!try_module_get(THIS_MODULE))
		return -EAGAIN;
	d->pinned = true;
	for (i = 0; i < D_NR; i++) {
		ret = tracepoint_probe_register(d->tp[i], diag_probe(i), d);
		if (ret)
			return ret;
		d->mask |= 1U << i;
		d->ever = true;
	}
	return 0;
}

static void diag_close(struct diag_observer *d)
{
	int i, ret;
	smp_store_release(&d->active, false);
	for (i = D_NR - 1; i >= 0; i--) {
		if (!(d->mask & (1U << i)))
			continue;
		ret = tracepoint_probe_unregister(d->tp[i], diag_probe(i), d);
		if (ret) {
			d->detach_error = ret;
			return; /* Preserve all residual registrations and self-pin. */
		}
		d->mask &= ~(1U << i);
	}
	if (d->ever)
		tracepoint_synchronize_unregister();
	d->drained = true;
	d->target = NULL;
	if (d->pinned) {
		d->pinned = false;
		module_put(THIS_MODULE);
	}
}

static int diag_format(char *buffer, size_t size, struct diag_observer *d)
{
	return snprintf(buffer, size,
		"diag_schema=1 setup_error=%d detach_error=%d mask=%u drained=%u "
		"trace_pinned=%u bad=%u events=%u phase=%u busy=%u "
		"finish_page=%u info_page=%u migrated=%lu reclaimed=%lu mapped=%lu "
		"isolate_fail=%u migrate_fail=%u test_fail=%u\n",
		d->setup_error, d->detach_error, d->mask, d->drained, d->pinned,
		d->bad, d->events, d->phase, d->busy, d->finish_page, d->info_page,
		d->migrated, d->reclaimed, d->mapped,
		d->isolate_fail, d->migrate_fail, d->test_fail);
}
