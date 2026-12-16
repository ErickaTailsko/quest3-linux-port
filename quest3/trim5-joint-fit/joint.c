// SPDX-License-Identifier: GPL-2.0-only
/* Allocation core. No module entry point, device interface or payload. */
#ifndef Q3RL_HOST_TEST
#include <linux/cma.h>
#include <linux/dma-map-ops.h>
#include <linux/gfp.h>
#include <linux/mm.h>
#include <linux/module.h>
#include <asm/memory.h>
#endif
#include "joint.h"

#define IMAGE_PAGES 6144U
#define IMAGE_BYTES (IMAGE_PAGES * Q3RL_PAGE)
#define POOL_BYTES (32ULL << 20)
#define BLOCK_ORDER 9U
#define JOINT_FLAGS (GFP_KERNEL | __GFP_NORETRY | __GFP_NOWARN)

static int freeze_record(struct joint_record *r)
{
	r->phase = JOINT_FROZEN;
	return -EBUSY;
}

/* Validate every live handle before any free, including partial acquisitions. */
static int handles_valid(const struct joint_record *r)
{
	unsigned int i, j;
	q3rl_u64 end, bytes;
	const struct q3rl_allocation *s;

	if (!r->pool || r->pool != READ_ONCE(dma_contiguous_default_area) ||
	    !r->base || r->base % (4ULL << 20) || r->base > (1ULL << 32) - POOL_BYTES ||
	    r->pinned != 1 || r->count > Q3RL_SLOT_COUNT ||
	    r->request.slot_count != r->count || r->peak != r->count)
		return 0;
	for (i = 0; i < Q3RL_SLOT_COUNT; i++) {
		s = &r->request.slots[i];
		if (i >= r->count) {
			if (r->pages[i] || s->bytes || s->start || s->provider || s->role)
				return 0;
			continue;
		}
		bytes = i ? Q3RL_ALIGN : IMAGE_BYTES;
		if (!r->pages[i] || s->role != i || s->bytes != bytes ||
		    s->provider != (i ? Q3RL_BUDDY_LABEL : Q3RL_DEFAULT_CMA_LABEL) ||
		    !s->start || s->start % Q3RL_ALIGN ||
		    q3rl_range_end(s->start, bytes, &end) ||
		    page_to_phys(r->pages[i]) != s->start)
			return 0;
		if (!i && (s->start < r->base || end > r->base + POOL_BYTES))
			return 0;
		if (i && q3rl_intersects(s->start, end, r->base, r->base + POOL_BYTES))
			return 0;
		for (j = 0; j < i; j++) {
			const struct q3rl_allocation *prev = &r->request.slots[j];

			if (r->pages[i] == r->pages[j] ||
			    q3rl_intersects(s->start, end, prev->start, prev->start + prev->bytes))
				return 0;
		}
	}
	return 1;
}

static int unwind(struct joint_record *r, int reason)
{
	unsigned int i;

	if (!handles_valid(r))
		return freeze_record(r);
	r->phase = JOINT_RELEASING;
	while (r->count) {
		i = r->count - 1;
		if (i)
			__free_pages(r->pages[i], BLOCK_ORDER);
		else if (!cma_release(r->pool, r->pages[i], IMAGE_PAGES))
			return freeze_record(r);
		r->pages[i] = NULL;
		r->request.slots[i] = (struct q3rl_allocation){ 0 };
		r->request.slot_count = --r->count;
	}
	r->pool = NULL;
	r->base = 0;
	r->phase = reason ? JOINT_REFUSED : JOINT_RELEASED;
	r->pinned = 0;
	module_put(THIS_MODULE);
	return reason;
}

int joint_release(struct joint_record *r)
{
	if (!r || r->phase != JOINT_HELD)
		return -EINVAL;
	if (r->count != Q3RL_SLOT_COUNT)
		return freeze_record(r);
	return unwind(r, 0);
}

int joint_acquire(struct joint_record *r, struct cma *verified_default,
		  q3rl_u64 verified_base)
{
	struct q3rl_geometry geometry;
	unsigned int i;
	int ret;

	if (!r || r->phase != JOINT_NEW)
		return -EINVAL;
	if (r->pinned || r->pool || r->base || r->count || r->peak || r->request.slot_count ||
	    r->pages[0] || r->pages[1] || r->pages[2])
		return freeze_record(r);
	r->phase = JOINT_REFUSED;
	if (PAGE_SHIFT != 12 || MAX_ORDER != 11 || !verified_default ||
	    verified_default != READ_ONCE(dma_contiguous_default_area) ||
	    !verified_base || verified_base % (4ULL << 20) ||
	    verified_base > (1ULL << 32) - POOL_BYTES)
		return -EINVAL;
	if (!try_module_get(THIS_MODULE))
		return -ENODEV;
	r->phase = JOINT_ACQUIRING;
	r->pinned = 1;
	r->pool = verified_default;
	r->base = verified_base;
	r->request = (struct q3rl_request){
		.image_file_bytes = 22643200, .image_size = 24248320,
		.image_offset = 0, .image_flags = 10,
		.initrd_file_bytes = 595037, .dtb_file_bytes = 698940,
	};
	for (i = 0; i < Q3RL_SLOT_COUNT; i++) {
		struct q3rl_allocation *s = &r->request.slots[i];

		if (!i)
			r->pages[i] = cma_alloc(r->pool, IMAGE_PAGES, BLOCK_ORDER, JOINT_FLAGS);
		else
			r->pages[i] = alloc_pages(JOINT_FLAGS, BLOCK_ORDER);
		if (!r->pages[i])
			return unwind(r, -ENOMEM);
		r->request.slot_count = ++r->count;
		r->peak = r->count;
		s->role = i;
		s->provider = i ? Q3RL_BUDDY_LABEL : Q3RL_DEFAULT_CMA_LABEL;
		s->bytes = i ? Q3RL_ALIGN : IMAGE_BYTES;
		s->start = page_to_phys(r->pages[i]);
		if (!handles_valid(r))
			return freeze_record(r);
	}
	ret = q3rl_validate_geometry(&r->request, &geometry);
	if (ret)
		return unwind(r, ret);
	r->phase = JOINT_HELD;
	return 0;
}
