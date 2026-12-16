/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef Q3_STAGE_H
#define Q3_STAGE_H
#include "../trim5-stream/stream.h"

struct stage_counts {
	unsigned int checked, written, verified, cleared, zeros;
};

int stage_trial(struct stream_state *s, struct joint_record *r,
		struct stage_counts *counts);
#endif
