/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef Q3_PATTERN_H
#define Q3_PATTERN_H
#include "../trim5-stream/stream.h"

struct pattern_counts {
	unsigned int written, verified, cleared, zeros;
};

int pattern_trial(struct stream_state *s, struct joint_record *r,
		  struct pattern_counts *counts);
#endif
