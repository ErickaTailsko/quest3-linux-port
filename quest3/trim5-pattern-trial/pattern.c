// SPDX-License-Identifier: GPL-2.0-only
/* Only private, freshly acquired grants. No caller-supplied data or addresses. */
#ifndef Q3RL_HOST_TEST
#include <linux/mm.h>
#include <linux/dma-map-ops.h>
#include <linux/string.h>
#include <asm/memory.h>
#endif
#include "pattern.h"

enum pass { FILL, CHECK, CLEAR, ZERO };

static int one_pass(const struct stream_state *s, const struct joint_record *r,
		    enum pass pass, unsigned int *done)
{
	static const unsigned int lengths[] = {5920, 146, 171};
	unsigned int i, j, k;

	if (*done || stream_review(s, r))
		return -EBUSY;
	for (i = 0; i < 3; i++) {
		const struct q3rl_segment *g = &s->geometry.slots[i];

		if (g->stage_bytes != lengths[i] * Q3RL_PAGE ||
		    g->payload_start != g->allocation_start ||
		    g->stage_bytes > g->allocation_bytes)
			return -EINVAL;
		for (j = 0; j < lengths[i]; j++) {
			struct page *page;
			q3rl_u64 *words;

			if (r->phase != JOINT_HELD || r->pinned != 1 ||
			    r->pool != READ_ONCE(dma_contiguous_default_area) ||
			    r->pool != s->pool || r->pages[i] != s->handles[i])
				return -EBUSY;
			page = nth_page(s->handles[i], j);
			words = page_address(page);
			if (!words || ((unsigned long)words & (Q3RL_PAGE - 1)) ||
			    !virt_addr_valid(words) || virt_to_page(words) != page ||
			    page_to_phys(page) != g->allocation_start + j * Q3RL_PAGE ||
			    PageCompound(page) || PageReserved(page) || PageSlab(page) ||
			    PageBuddy(page) || PageLRU(page) || PageHWPoison(page) ||
			    page_ref_count(page) != (int)(!i || !j) ||
			    page_mapped(page) || page_maybe_dma_pinned(page))
				return -EBUSY;
			if (pass == CLEAR) {
				memzero_explicit(words, Q3RL_PAGE);
			} else {
				for (k = 0; k < Q3RL_PAGE / sizeof(*words); k++) {
					q3rl_u64 value = 0xa55a69c300000000ULL |
						((q3rl_u64)i << 28) | (j << 10) | k;

					if (pass == FILL)
						WRITE_ONCE(words[k], value);
					else if (READ_ONCE(words[k]) != (pass == ZERO ? 0 : value))
						return -EIO;
				}
			}
			++*done;
		}
	}
	return *done == 6237 ? 0 : -EINVAL;
}

int pattern_trial(struct stream_state *s, struct joint_record *r,
		  struct pattern_counts *counts)
{
	int ret;

	if (!s || !r || !counts || counts->written || counts->verified ||
	    counts->cleared || counts->zeros || s->phase != STREAM_NEW)
		return -EINVAL;
	ret = stream_begin(s, r);
	if (!ret)
		ret = one_pass(s, r, FILL, &counts->written);
	if (!ret)
		ret = one_pass(s, r, CHECK, &counts->verified);
	if (!ret)
		ret = one_pass(s, r, CLEAR, &counts->cleared);
	if (!ret)
		ret = one_pass(s, r, ZERO, &counts->zeros);
	if (!ret)
		ret = stream_review(s, r);
	s->phase = STREAM_STOP;
	return ret;
}
