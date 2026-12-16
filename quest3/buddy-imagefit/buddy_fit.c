// SPDX-License-Identifier: GPL-2.0-only
/*
 * Offline experimental allocator core. No module_init, sysfs or payload access.
 * Kernel integration, protected build and runtime review are still required.
 */
#include <linux/errno.h>
#include <linux/gfp.h>
#include <linux/mm.h>
#include <linux/module.h>
#include "buddy_fit.h"

static int q3_buddy_geometry(struct q3_buddy_fit *fit)
{
	phys_addr_t sorted[Q3_BUDDY_COUNT];
	unsigned int i, j;
	phys_addr_t value;

	if (fit->count != Q3_BUDDY_COUNT)
		return -EINVAL;
	for (i = 0; i < Q3_BUDDY_COUNT; i++) {
		value = fit->physical[i];
		if (value & (Q3_BUDDY_BLOCK_BYTES - 1))
			return -ERANGE;
		if (value > (phys_addr_t)-1 - (Q3_BUDDY_BLOCK_BYTES - 1))
			return -ERANGE;
		sorted[i] = value;
	}
	/* Sort addresses only; original allocator handles stay in original slots. */
	for (i = 1; i < Q3_BUDDY_COUNT; i++) {
		value = sorted[i];
		j = i;
		while (j && sorted[j - 1] > value) {
			sorted[j] = sorted[j - 1];
			j--;
		}
		sorted[j] = value;
	}
	for (i = 1; i < Q3_BUDDY_COUNT; i++)
		if (sorted[i - 1] > (phys_addr_t)-1 - Q3_BUDDY_BLOCK_BYTES ||
		    sorted[i] != sorted[i - 1] + Q3_BUDDY_BLOCK_BYTES)
			return -ENOSPC;
	if (sorted[0] > (phys_addr_t)-1 - Q3_BUDDY_TOTAL_BYTES)
		return -ERANGE;
	fit->base = sorted[0];
	for (i = 0; i < Q3_BUDDY_COUNT; i++)
		if (fit->physical[i] == fit->base)
			fit->base_page = fit->pages[i];
	return 0;
}

int q3_buddy_fit_release(struct q3_buddy_fit *fit)
{
	unsigned int i, j;

	if (!fit || fit->phase != Q3_BUDDY_HELD || !fit->self_ref ||
	    !fit->count || fit->count > Q3_BUDDY_COUNT)
		return -EINVAL;
	/* Validate the entire handle list before the first irreversible release. */
	for (i = 0; i < fit->count; i++) {
		if (!fit->pages[i])
			goto uncertain;
		for (j = 0; j < i; j++)
			if (fit->pages[i] == fit->pages[j] ||
			    fit->physical[i] == fit->physical[j])
				goto uncertain;
	}
	for (i = 0; i < fit->count; i++) {
		__free_pages(fit->pages[i], Q3_BUDDY_ORDER);
		fit->pages[i] = NULL;
		fit->physical[i] = 0;
	}
	fit->count = 0;
	fit->base_page = NULL;
	fit->base = 0;
	fit->phase = Q3_BUDDY_RELEASED;
	fit->self_ref = false;
	module_put(THIS_MODULE);
	return 0;
uncertain:
	fit->phase = Q3_BUDDY_FROZEN;
	return -EBUSY;
}

int q3_buddy_fit_acquire(struct q3_buddy_fit *fit)
{
	unsigned int i, j;
	int error;
	struct page *page;
	phys_addr_t address;

	if (!fit || fit->phase != Q3_BUDDY_IDLE || fit->attempted ||
	    fit->self_ref || fit->count || fit->base_page || fit->base)
		return -EINVAL;
	for (i = 0; i < Q3_BUDDY_COUNT; i++)
		if (fit->pages[i] || fit->physical[i])
			return -EINVAL;
	/* Restrict this candidate to the already reviewed 4 KiB/MAX_ORDER11 ABI. */
	if (PAGE_SHIFT != 12 || MAX_ORDER != 11)
		return -EOPNOTSUPP;
	fit->attempted = true;
	if (!try_module_get(THIS_MODULE)) {
		fit->phase = Q3_BUDDY_REFUSED;
		return -ENODEV;
	}
	fit->self_ref = true;
	fit->phase = Q3_BUDDY_HELD;
	for (i = 0; i < Q3_BUDDY_COUNT; i++) {
		/* No MOVABLE/HIGHMEM/NOFAIL/zeroing, fallback loop or size escalation. */
		page = alloc_pages(GFP_KERNEL | __GFP_NORETRY | __GFP_NOWARN,
				   Q3_BUDDY_ORDER);
		if (!page) {
			error = -ENOMEM;
			goto refused;
		}
		address = page_to_phys(page);
		fit->pages[i] = page;
		fit->physical[i] = address;
		fit->count++;
		for (j = 0; j < i; j++)
			if (fit->pages[j] == page || fit->physical[j] == address) {
				fit->phase = Q3_BUDDY_FROZEN;
				return -EBUSY;
			}
	}
	error = q3_buddy_geometry(fit);
	if (!error)
		return 0;
refused:
	if (fit->count) {
		if (q3_buddy_fit_release(fit))
			return -EBUSY;
	} else {
		fit->phase = Q3_BUDDY_RELEASED;
		fit->self_ref = false;
		module_put(THIS_MODULE);
	}
	fit->phase = Q3_BUDDY_REFUSED;
	return error;
}
