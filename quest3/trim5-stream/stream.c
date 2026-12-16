// SPDX-License-Identifier: GPL-2.0-only
/* Data-only transform and verification. No allocation, mapping or device I/O. */
#include "stream.h"
#ifdef Q3RL_HOST_TEST
#include <string.h>
#include <assert.h>
#define HASH_INIT(h) assert(SHA256_Init(h) == 1)
#define HASH_UPDATE(h, p, n) assert(SHA256_Update(h, p, n) == 1)
#define HASH_FINAL(h, p) assert(SHA256_Final(p, h) == 1)
#else
#include <linux/string.h>
#define HASH_INIT sha256_init
#define HASH_UPDATE sha256_update
#define HASH_FINAL sha256_final
#endif

#ifndef Q3_METADATA_ONLY
/* Exact trim5, original initrd and DT06 with prepared args and two zero cells. */
static const unsigned char digests[3][32 + 1] = {
	"\xeb\x45\x1e\x39\xef\xe7\x89\x01\xcb\xb6\x07\x4e\x3f\x7e\x9c\x67"
	"\x6c\xe1\x67\xd0\x64\x21\x89\xbd\x42\x3d\xaf\x75\xff\x6d\x78\x6f",
	"\x32\xdc\xe3\x69\x5e\x18\x4d\xbe\xa3\x73\x8c\x07\x50\xd7\x6a\xe2"
	"\x11\xfe\x19\xb5\x64\xcc\x23\xe8\x33\x75\xca\xd0\x4d\x19\xe3\x4e",
	"\xb6\xaa\xa9\xf1\xbb\x78\x27\xac\xe3\x3f\x51\x31\x30\x16\x25\x90"
	"\xaa\xa9\xa7\x9b\x70\xc1\x05\x57\x99\x9f\x17\x3d\x4c\x48\xba\x69",
};
#endif

static int stop_stream(struct stream_state *s)
{
	s->phase = STREAM_STOP;
	return -EINVAL;
}

static int still_held(const struct stream_state *s, const struct joint_record *r)
{
	unsigned int i;

	if (!r || r->phase != JOINT_HELD || r->pinned != 1 || r->count != 3 ||
	    r->peak != 3 || r->request.slot_count != 3 || !s->pool ||
	    s->pool != r->pool || !s->base || s->base != r->base ||
	    r->request.image_offset || r->request.image_flags != 10 ||
	    r->request.image_file_bytes != 22643200 || r->request.image_size != 24248320 ||
	    r->request.initrd_file_bytes != 595037 || r->request.dtb_file_bytes != 698776)
		return 0;
	for (i = 0; i < 3; i++) {
		const struct q3rl_allocation *a = &r->request.slots[i];
		const struct q3rl_segment *g = &s->geometry.slots[i];

		if (!s->handles[i] || s->handles[i] != r->pages[i] ||
		    a->role != i || a->start != g->allocation_start ||
		    a->bytes != g->allocation_bytes ||
		    a->provider != (i ? Q3RL_BUDDY_LABEL : Q3RL_DEFAULT_CMA_LABEL))
			return 0;
	}
	return 1;
}

int stream_begin(struct stream_state *s, const struct joint_record *r)
{
	unsigned int i;

	if (!s)
		return -EINVAL;
	if (s->phase != STREAM_NEW || !r || s->role || s->offset ||
	    q3rl_validate_geometry(&r->request, &s->geometry))
		return stop_stream(s);
	s->pool = r->pool;
	s->base = r->base;
	for (i = 0; i < 3; i++)
		s->handles[i] = r->pages[i];
	if (!still_held(s, r) || s->base % (4ULL << 20) ||
	    s->base > (1ULL << 32) - (32ULL << 20) ||
	    s->geometry.slots[0].allocation_start < s->base ||
	    s->geometry.slots[0].allocation_end > s->base + (32ULL << 20) ||
	    r->pages[0] == r->pages[1] ||
	    r->pages[0] == r->pages[2] || r->pages[1] == r->pages[2])
		return stop_stream(s);
	for (i = 1; i < 3; i++)
		if (q3rl_intersects(s->base, s->base + (32ULL << 20),
				    s->geometry.slots[i].allocation_start,
				    s->geometry.slots[i].allocation_end))
			return stop_stream(s);
	s->phase = STREAM_CHECK;
	return 0;
}

#ifndef Q3_METADATA_ONLY
static void put_cell(unsigned char *p, q3rl_u64 value)
{
	unsigned int i;

	for (i = 0; i < 8; i++)
		p[i] = value >> (56 - 8 * i);
}

int stream_step(struct stream_state *s, const struct joint_record *r,
		enum stream_phase phase, unsigned int role, unsigned int offset,
		unsigned char *scratch, unsigned int n)
{
	const struct q3rl_segment *g;
	unsigned int bytes;
	unsigned char digest[32];

	if (!s)
		return -EINVAL;
	if (!scratch || phase < STREAM_CHECK || phase > STREAM_READ ||
	    phase != s->phase || role >= 3 || role != s->role ||
	    offset != s->offset || !still_held(s, r))
		return stop_stream(s);
	g = &s->geometry.slots[role];
	if (offset >= g->stage_bytes || offset % Q3RL_PAGE)
		return stop_stream(s);
	bytes = offset < g->file_bytes ? g->file_bytes - offset : 0;
	if (bytes > Q3RL_PAGE)
		bytes = Q3RL_PAGE;
	if (n != (phase == STREAM_READ ? Q3RL_PAGE : bytes))
		return stop_stream(s);
	if (!offset) {
		HASH_INIT(&s->staged);
		if (phase != STREAM_READ)
			HASH_INIT(&s->source);
	}
	if (phase != STREAM_READ) {
		HASH_UPDATE(&s->source, scratch, bytes);
		memset(scratch + bytes, 0, Q3RL_PAGE - bytes);
		if (role == Q3RL_DTB && !offset) {
			/* Offsets only valid for the fixed zero-cell template above. */
			put_cell(scratch + 3824, s->geometry.initrd_start);
			put_cell(scratch + 3804, s->geometry.initrd_end);
		}
	}
	HASH_UPDATE(&s->staged, scratch, Q3RL_PAGE);
	s->offset += Q3RL_PAGE;
	if (s->offset < g->stage_bytes)
		return 0;
	if (phase != STREAM_READ) {
		HASH_FINAL(&s->source, digest);
		if (memcmp(digest, digests[role], sizeof(digest)))
			return stop_stream(s);
	}
	HASH_FINAL(&s->staged, digest);
	if (phase == STREAM_CHECK)
		memcpy(s->expected[role], digest, sizeof(digest));
	else if (memcmp(s->expected[role], digest, sizeof(digest)))
		return stop_stream(s);
	s->offset = 0;
	if (++s->role == 3) {
		s->role = 0;
		s->phase++;
	}
	return 0;
}
#endif
