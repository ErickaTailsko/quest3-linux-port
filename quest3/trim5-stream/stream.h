/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef TRIM5_STREAM_H
#define TRIM5_STREAM_H
#include "../trim5-joint-fit/joint.h"
#ifdef Q3RL_HOST_TEST
#include <openssl/sha.h>
typedef SHA256_CTX stream_hash;
#else
#include <crypto/sha.h>
typedef struct sha256_state stream_hash;
#endif

enum stream_phase { STREAM_NEW, STREAM_CHECK, STREAM_COPY, STREAM_READ, STREAM_OK, STREAM_STOP };
struct stream_state {
	enum stream_phase phase;
	unsigned int role, offset;
	struct q3rl_geometry geometry;
	struct page *handles[3];
	struct cma *pool;
	q3rl_u64 base;
	stream_hash source, staged;
	unsigned char expected[3][32];
};

/* Serialized caller supplies one private scratch page. No destination pointer. */
int stream_begin(struct stream_state *s, const struct joint_record *r);
int stream_review(const struct stream_state *s, const struct joint_record *r);
int stream_step(struct stream_state *s, const struct joint_record *r,
		enum stream_phase phase, unsigned int role, unsigned int offset,
		unsigned char *scratch, unsigned int n);
#endif
