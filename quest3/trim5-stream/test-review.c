/* Synthetic metadata only; neither actual mappings nor a module. */
#define Q3RL_HOST_TEST
#include <assert.h>
#include <stdio.h>
#include "stream.h"
#include "stream.c"
#define READ_ONCE(x) (x)
#define PAGE_SHIFT 12
struct cma { int id; };
struct page {
	q3rl_u64 pa;
	int refs, mapped, pinned, reserved, valid, compound;
	void *address;
};
static struct cma pool;
static struct cma *dma_contiguous_default_area = &pool;
static struct page pages[7168];
static unsigned char aliases[7168][4096] __attribute__((aligned(4096)));
#define nth_page(p, j) ((p) + (j))
#define page_to_pfn(p) ((p)->pa >> 12)
#define pfn_valid(n) ((n) > 0)
#define page_to_phys(p) ((p)->pa)
#define PageCompound(p) ((p)->compound)
#define PageReserved(p) ((p)->reserved)
#define PageSlab(p) 0
#define PageBuddy(p) 0
#define PageLRU(p) 0
#define PageHWPoison(p) 0
#define page_ref_count(p) ((p)->refs)
#define page_mapped(p) ((p)->mapped)
#define page_maybe_dma_pinned(p) ((p)->pinned)
#define page_address(p) ((p)->address)
#define virt_to_page(a) (pages + ((unsigned char (*)[4096])(a) - aliases))
#define virt_addr_valid(a) (virt_to_page(a)->valid)
#include "review.c"

int main(void)
{
	struct joint_record r = {
		.pool = &pool, .base = 128ULL << 20, .phase = JOINT_HELD,
		.pinned = 1, .count = 3, .peak = 3,
		.request = { .slot_count = 3, .image_size = 24248320,
			.image_file_bytes = 22643200, .image_flags = 10,
			.initrd_file_bytes = 595037, .dtb_file_bytes = 698776 }
	};
	struct stream_state s = {0};
	unsigned int index = 0;

	for (unsigned i = 0; i < 3; i++) {
		struct q3rl_allocation *a = &r.request.slots[i];
		a->start = r.base + i * (64ULL << 20);
		a->bytes = (i ? 2ULL : 24ULL) << 20;
		a->provider = i ? Q3RL_BUDDY_LABEL : Q3RL_DEFAULT_CMA_LABEL;
		a->role = i;
		r.pages[i] = pages + index;
		for (unsigned j = 0; j < a->bytes / 4096; j++, index++)
			pages[index] = (struct page){.pa = a->start + j * 4096,
				.refs = !i || !j, .valid = 1, .address = aliases[index]};
	}
	assert(index == 7168 && !stream_begin(&s, &r) && !stream_review(&s, &r));
	unsigned int probes[] = {0, 1, 5919, 6143, 6144, 6145, 6655, 6656, 7167};
	for (unsigned i = 0; i < sizeof(probes)/sizeof(probes[0]); i++) {
		struct page *p = pages + probes[i], original = *p;
#define REFUSE(field, value) do { p->field = (value); assert(stream_review(&s, &r)); *p = original; } while (0)
		REFUSE(refs, p->refs + 1);
		REFUSE(mapped, 1);
		REFUSE(pinned, 1);
		REFUSE(reserved, 1);
		REFUSE(compound, 1);
		REFUSE(pa, p->pa + 4096);
		REFUSE(valid, 0);
		REFUSE(address, NULL);
		REFUSE(address, aliases[probes[i] ^ 1]);
	}
	assert(!stream_review(&s, &r));
	r.phase = JOINT_RELEASED;
	assert(stream_review(&s, &r));
	puts("PASS 7168 synthetic pages, CMA/buddy references, padding and alias mismatch");
}
