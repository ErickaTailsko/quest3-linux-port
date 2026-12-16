/* Host-only synthetic allocator. No page contents exist in this fixture. */
#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
#define Q3RL_HOST_TEST
#include "joint.h"
#define PAGE_SHIFT 12
#define MAX_ORDER 11
#define READ_ONCE(x) (x)
#define GFP_KERNEL 1
#define __GFP_NORETRY 2
#define __GFP_NOWARN 4
#define THIS_MODULE 1
struct cma { int id; };
struct page { q3rl_u64 pa; };
static struct cma pool, other;
static struct cma *dma_contiguous_default_area;
static struct page pages[3];
static struct joint_record record;
static int calls, live, freed, pinned, fail_at, deny_pin, fail_free, alias;

static int try_module_get(int owner)
{
	assert(owner == 1 && !pinned);
	return pinned = !deny_pin;
}
static void module_put(int owner)
{
	assert(owner == 1 && pinned && !live);
	pinned = 0;
}
static struct page *take(int flags)
{
	assert(flags == 7 && pinned && calls < 3 && calls == live);
	assert(record.phase == JOINT_ACQUIRING && record.count == (unsigned)live);
	if (++calls == fail_at)
		return NULL;
	live++;
	return alias && live == 3 ? pages + 1 : pages + live - 1;
}
static struct page *cma_alloc(struct cma *area, unsigned count, unsigned order, int flags)
{
	assert(area == &pool && count == 6144 && order == 9 && !calls);
	return take(flags);
}
static struct page *alloc_pages(int flags, unsigned order)
{
	assert(calls >= 1 && order == 9);
	return take(flags);
}
static void __free_pages(struct page *p, unsigned order)
{
	assert(pinned && order == 9 && live > 1 && p == pages + live - 1);
	assert(record.phase == JOINT_RELEASING);
	live--;
	freed++;
}
static bool cma_release(struct cma *area, struct page *p, unsigned count)
{
	assert(pinned && area == &pool && live == 1 && p == pages && count == 6144);
	assert(record.phase == JOINT_RELEASING);
	if (fail_free)
		return false;
	live--;
	freed++;
	return true;
}
static q3rl_u64 page_to_phys(struct page *p) { return p->pa; }
#include "joint.c"

static void reset(void)
{
	record = (struct joint_record){0};
	calls = live = freed = pinned = fail_at = deny_pin = fail_free = alias = 0;
	dma_contiguous_default_area = &pool;
	pages[0].pa = 64 * Q3RL_ALIGN;
	pages[1].pa = 128 * Q3RL_ALIGN;
	pages[2].pa = 129 * Q3RL_ALIGN;
}
static int acquire(void) { return joint_acquire(&record, &pool, 64 * Q3RL_ALIGN); }
static void frozen(int expected)
{
	int before = freed;
	assert(live == expected && record.count == (unsigned)expected);
	assert(record.phase == JOINT_FROZEN && pinned && record.pinned);
	assert(joint_release(&record) == -EINVAL && acquire() == -EINVAL);
	assert(freed == before && live == expected && pinned);
}
int main(void)
{
	struct q3rl_geometry g;
	for (int i = 0; i < 5; i++) {
		reset();
		pages[0].pa += i * Q3RL_ALIGN;
		assert(!acquire() && live == 3 && pinned && !freed);
		assert(record.phase == JOINT_HELD && acquire() == -EINVAL);
		assert(!q3rl_validate_geometry(&record.request, &g));
		assert(g.total_request_bytes == 28ULL << 20 && !g.boot_ready);
		assert(g.slots[0].zero_tail_bytes == 1605120);
		assert(!joint_release(&record) && !live && !pinned && freed == 3);
		assert(joint_release(&record) == -EINVAL && acquire() == -EINVAL);
	}
	for (int i = 1; i <= 3; i++) {
		reset(); fail_at = i;
		assert(acquire() == -ENOMEM && calls == i && freed == i-1);
		assert(!live && !pinned && record.phase == JOINT_REFUSED);
		assert(acquire() == -EINVAL);
	}
	reset(); deny_pin = 1;
	assert(acquire() == -ENODEV && !calls && !pinned);
	reset(); dma_contiguous_default_area = &other;
	assert(acquire() == -EINVAL && !calls);
	reset(); pages[1].pa = 34 * Q3RL_GIB;
	assert(acquire() == -ERANGE && freed == 3 && !pinned && !live);
	reset(); pages[1].pa = pages[0].pa + IMAGE_BYTES;
	assert(acquire() == -EBUSY && !freed); frozen(2);
	reset(); pages[0].pa += 5 * Q3RL_ALIGN;
	assert(acquire() == -EBUSY && !freed); frozen(1);
	reset(); pages[2].pa = pages[1].pa;
	assert(acquire() == -EBUSY && !freed); frozen(3);
	reset(); alias = 1;
	assert(acquire() == -EBUSY && !freed); frozen(3);
	reset(); pages[2].pa++;
	assert(acquire() == -EBUSY && !freed); frozen(3);
	reset(); assert(!acquire()); record.pages[0] = NULL;
	assert(joint_release(&record) == -EBUSY && !freed); frozen(3);
	reset(); assert(!acquire()); dma_contiguous_default_area = &other;
	assert(joint_release(&record) == -EBUSY && !freed); frozen(3);
	reset(); assert(!acquire()); fail_free = 1;
	assert(joint_release(&record) == -EBUSY && freed == 2); frozen(1);
	reset(); fail_at = 3; fail_free = 1;
	assert(acquire() == -EBUSY && freed == 1); frozen(1);
	puts("PASS trim5 joint C: simultaneous grants, partial failures, reverse frees, geometry and residual freeze");
}
