/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef Q3_JOINT_H
#define Q3_JOINT_H
#include "../layout-review/returned-layout-core.h"

struct cma;
struct page;
enum joint_phase {
	JOINT_NEW, JOINT_ACQUIRING, JOINT_HELD, JOINT_RELEASING,
	JOINT_RELEASED, JOINT_REFUSED, JOINT_FROZEN
};

/* Caller must serialize and keep this record in persistent core storage. */
struct joint_record {
	struct cma *pool;
	q3rl_u64 base;
	struct page *pages[Q3RL_SLOT_COUNT];
	struct q3rl_request request;
	unsigned int count, peak;
	enum joint_phase phase;
	unsigned int pinned;
};

int joint_acquire(struct joint_record *r, struct cma *verified_default,
		  q3rl_u64 verified_base);
int joint_release(struct joint_record *r);
#endif
