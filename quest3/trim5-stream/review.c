// SPDX-License-Identifier: GPL-2.0-only
/* Metadata observations for owned, serialized grants only. No payload access.
 * Not proof of PTE permissions, alias exclusion, or absence of DMA.
 */
#ifndef Q3RL_HOST_TEST
#include <linux/mm.h>
#include <linux/dma-map-ops.h>
#include <asm/memory.h>
#endif
#include "stream.h"

int stream_review(const struct stream_state *s, const struct joint_record *r)
{
	unsigned int i, j;
	const struct q3rl_segment *g;
	struct page *page;
	void *addr;

	if (!s || !r || s->phase < STREAM_CHECK || s->phase > STREAM_OK ||
	    r->phase != JOINT_HELD || r->count != 3 || r->peak != 3 || r->pinned != 1 ||
	    r->request.slot_count != 3 || !r->pool || r->pool != s->pool ||
	    r->pool != READ_ONCE(dma_contiguous_default_area) || r->base != s->base ||
	    PAGE_SHIFT != 12)
		return -EINVAL;
	for (i = 0; i < 3; i++) {
		g = &s->geometry.slots[i];
		if (!s->handles[i] || r->pages[i] != s->handles[i] ||
		    r->request.slots[i].role != i ||
		    r->request.slots[i].start != g->allocation_start ||
		    r->request.slots[i].bytes != g->allocation_bytes ||
		    g->allocation_bytes != (i ? 2ULL : 24ULL) << 20)
			return -EINVAL;
		for (j = 0; j < g->allocation_bytes / Q3RL_PAGE; j++) {
			page = nth_page(s->handles[i], j);
			if (!pfn_valid(page_to_pfn(page)) ||
			    page_to_phys(page) != g->allocation_start + j * Q3RL_PAGE ||
			    PageCompound(page) || PageReserved(page) || PageSlab(page) ||
			    PageBuddy(page) || PageLRU(page) || PageHWPoison(page) ||
			    page_ref_count(page) != (int)(!i || !j) ||
			    page_mapped(page) || page_maybe_dma_pinned(page))
				return -EBUSY;
			addr = page_address(page);
			if (!addr || ((unsigned long)addr & (Q3RL_PAGE - 1)) ||
			    !virt_addr_valid(addr) || virt_to_page(addr) != page)
				return -ERANGE;
		}
	}
	return 0;
}
