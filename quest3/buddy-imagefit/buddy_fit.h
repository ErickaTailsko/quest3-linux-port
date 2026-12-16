/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef Q3_BUDDY_FIT_H
#define Q3_BUDDY_FIT_H

#include <linux/mm_types.h>
#include <linux/types.h>

#define Q3_BUDDY_COUNT 7U
#define Q3_BUDDY_ORDER 10U
#define Q3_BUDDY_BLOCK_BYTES (4ULL * 1024 * 1024)
#define Q3_BUDDY_TOTAL_BYTES (Q3_BUDDY_COUNT * Q3_BUDDY_BLOCK_BYTES)

enum q3_buddy_phase {
	Q3_BUDDY_IDLE,
	Q3_BUDDY_HELD,
	Q3_BUDDY_RELEASED,
	Q3_BUDDY_REFUSED,
	Q3_BUDDY_FROZEN,
};

/*
 * Core storage, zero-initialized once. Caller must serialize all operations.
 * Seven separate grants, not a compound order-13 page or one ACR grant.
 * Do not publish this record, reset it for retry, or free its storage while
 * self_ref is true. This core has no module entrypoint or device interface.
 */
struct q3_buddy_fit {
	enum q3_buddy_phase phase;
	bool attempted;
	bool self_ref;
	unsigned int count;
	struct page *pages[Q3_BUDDY_COUNT];
	phys_addr_t physical[Q3_BUDDY_COUNT];
	struct page *base_page;
	phys_addr_t base;
};

int q3_buddy_fit_acquire(struct q3_buddy_fit *fit);
int q3_buddy_fit_release(struct q3_buddy_fit *fit);

#endif
