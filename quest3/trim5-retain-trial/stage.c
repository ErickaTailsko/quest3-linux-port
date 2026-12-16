// SPDX-License-Identifier: GPL-2.0-only
/* Only private, freshly acquired grants. No caller-supplied data or addresses. */
#ifndef Q3RL_HOST_TEST
#include <linux/mm.h>
#include <linux/init.h>
#include <linux/delay.h>
#include <linux/ktime.h>
#include <asm/cpufeature.h>
#include <asm/sysreg.h>
#include <linux/dma-map-ops.h>
#include <linux/string.h>
#include <asm/memory.h>
#endif
#include "stage.h"

extern const unsigned char q3_image[22643200], q3_initrd[595037], q3_template[698776];
static unsigned char scratch[4096] __initdata;
static struct stream_state second __initdata;

/* Observation only. Never used as an effect bound or maintenance stride. */
static unsigned int __init line_sample(void)
{
	q3rl_u64 ctr = read_sanitised_ftr_reg(SYS_CTR_EL0);

	return ctr ? 4U << ((ctr >> 16) & 15) : 0;
}
enum pass { SOURCE = STREAM_CHECK, FILL = STREAM_COPY, CHECK = STREAM_READ, CLEAR, ZERO };

static int __init one_pass(struct stream_state *s, const struct joint_record *r,
		    enum pass pass, unsigned int *done)
{
	static const unsigned int lengths[] = {5920, 146, 171};
	const unsigned char *const inputs[] = {q3_image, q3_initrd, q3_template};
	static const unsigned int sizes[] = {sizeof(q3_image), sizeof(q3_initrd), sizeof(q3_template)};
	unsigned int i, j, k;

	if (*done || s->phase != (pass <= CHECK ? (enum stream_phase)pass : STREAM_OK) ||
	    stream_review(s, r))
		return -EBUSY;
	for (i = 0; i < 3; i++) {
		const struct q3rl_segment *g = &s->geometry.slots[i];

		if (g->file_bytes != sizes[i] || g->stage_bytes != lengths[i] * Q3RL_PAGE ||
		    g->payload_start != g->allocation_start ||
		    g->stage_bytes > g->allocation_bytes)
			return -EINVAL;
		for (j = 0; j < lengths[i]; j++) {
			struct page *page;
			q3rl_u64 *words;
			unsigned int off = j * 4096, n = 0;

			if (pass == SOURCE || pass == FILL) {
				if (off < sizes[i]) {
					n = sizes[i] - off;
					if (n > sizeof(scratch))
						n = sizeof(scratch);
					memcpy(scratch, inputs[i] + off, n);
				}
				if (stream_step(s, r, (enum stream_phase)pass, i, off, scratch, n))
					return -EBADMSG;
				if (pass == SOURCE) {
					++*done;
					continue;
				}
			}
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
			if (pass == FILL) {
				memcpy(words, scratch, sizeof(scratch));
			} else if (pass == CHECK) {
				memcpy(scratch, words, sizeof(scratch));
				if (stream_step(s, r, STREAM_READ, i, off, scratch, sizeof(scratch)))
					return -EBADMSG;
			} else if (pass == CLEAR) {
				memzero_explicit(words, Q3RL_PAGE);
			} else {
				for (k = 0; k < Q3RL_PAGE / sizeof(*words); k++)
					if (READ_ONCE(words[k]))
						return -EIO;
			}
			++*done;
		}
	}
	return *done == 6237 ? 0 : -EINVAL;
}

int __init stage_trial(struct stream_state *s, struct joint_record *r,
		       struct stage_counts *counts)
{
	int ret;
	q3rl_u64 before;

	if (!s || !r || !counts || counts->checked || counts->written || counts->verified ||
	    counts->rechecked || counts->wait_ns || counts->line_before || counts->line_after ||
	    counts->cleared || counts->zeros || s->phase != STREAM_NEW)
		return -EINVAL;
	ret = stream_begin(s, r);
	if (!ret)
		ret = one_pass(s, r, SOURCE, &counts->checked);
	if (!ret)
		ret = one_pass(s, r, FILL, &counts->written);
	if (!ret) {
		/* Both readbacks must match CHECK's original expected digests. */
		second = *s;
		ret = one_pass(s, r, CHECK, &counts->verified);
	}
	if (!ret && (s->phase != STREAM_OK || stream_review(s, r)))
		ret = -EBUSY;
	if (!ret) {
		counts->line_before = line_sample();
		before = ktime_get_ns();
		msleep(100);
		counts->wait_ns = ktime_get_ns() - before;
		counts->line_after = line_sample();
		ret = one_pass(&second, r, CHECK, &counts->rechecked);
		if (!ret && second.phase != STREAM_OK)
			ret = -EINVAL;
	}
	if (!ret)
		ret = one_pass(s, r, CLEAR, &counts->cleared);
	if (!ret)
		ret = one_pass(s, r, ZERO, &counts->zeros);
	if (!ret)
		ret = stream_review(s, r);
	memzero_explicit(scratch, sizeof(scratch));
	memzero_explicit(&second, sizeof(second));
	memzero_explicit(s, sizeof(*s));
	s->phase = STREAM_STOP;
	return ret;
}
