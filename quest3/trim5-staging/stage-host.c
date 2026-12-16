/* SPDX-License-Identifier: GPL-2.0-only */
/* Host fixture only. Included after the synthetic joint allocator. */
#ifndef Q3RL_HOST_TEST
#error Requires synthetic providers
#endif
#include <stdlib.h>
#include <string.h>

static unsigned char image[24 << 20], initrd[2 << 20], dt[2 << 20];
/* Host-only reference, never shared with the three destination arrays. */
static unsigned char reference[23937013];
static unsigned char *const memory[] = {image, initrd, dt};
static const size_t capacity[] = {sizeof(image), sizeof(initrd), sizeof(dt)};
static struct q3rl_geometry layout;

static int held(void)
{
	struct q3rl_geometry now;
	if (record.phase != JOINT_HELD || !handles_valid(&record) ||
	    q3rl_validate_geometry(&record.request, &now))
		return 0;
	for (unsigned i = 0; i < 3; i++) {
		const struct q3rl_segment *s = &now.slots[i];
		if (record.pages[i] != pages + i || s->allocation_bytes != capacity[i] ||
		    s->allocation_start != s->payload_start ||
		    s->payload_start != layout.slots[i].payload_start ||
		    s->file_bytes != layout.slots[i].file_bytes ||
		    s->stage_bytes != layout.slots[i].stage_bytes)
			return 0;
	}
	return 1;
}

static int transfer(int fault)
{
	unsigned char page[4096];
	size_t offset = 0;
	if (!held())
		return -EINVAL;
	if (fread(reference, 1, sizeof(reference), stdin) != sizeof(reference) ||
	    fgetc(stdin) != EOF || ferror(stdin))
		return -EIO;
	for (unsigned i = 0; i < 3; i++) {
		const struct q3rl_segment *s = &layout.slots[i];
		if (s->file_bytes > sizeof(reference) - offset)
			return -ERANGE;
		for (size_t off = 0; off < s->stage_bytes; off += sizeof(page)) {
			size_t n = off < s->file_bytes ? s->file_bytes - off : 0;
			if (n > sizeof(page))
				n = sizeof(page);
			memset(page, 0, sizeof(page));
			if (n)
				memcpy(page, reference + offset + off, n);
			memcpy(memory[i] + off, page, sizeof(page));
		}
		offset += s->file_bytes;
	}
	if (offset != sizeof(reference))
		return -ERANGE;
	if (fault == 1)
		image[layout.slots[0].file_bytes - 1] ^= 1;
	if (fault == 2)
		initrd[layout.slots[1].file_bytes] ^= 1;
	if (fault == 3)
		dt[layout.slots[2].stage_bytes] ^= 1;
	if (!held())
		return -EINVAL;
	offset = 0;
	for (unsigned i = 0; i < 3; i++) {
		size_t size = layout.slots[i].stage_bytes;
		size_t bytes = layout.slots[i].file_bytes;
		if (memcmp(memory[i], reference + offset, bytes))
			return -EBADMSG;
		offset += bytes;
		for (size_t j = bytes; j < size; j++)
			if (memory[i][j])
				return -EBADMSG;
		for (size_t j = size; j < capacity[i]; j++)
			if (memory[i][j] != 0xa5)
				return -ERANGE;
	}
	if (!held())
		return -EINVAL;
	for (unsigned i = 0; i < 3; i++) {
		size_t size = layout.slots[i].stage_bytes;
		if (fwrite(memory[i], 1, size, stdout) != size)
			return -EIO;
	}
	return fflush(stdout) ? -EIO : 0;
}

int main(int argc, char **argv)
{
	int fault = argc == 2 ? atoi(argv[1]) : 0;
	reset();
	/* Synthetic placement above 4 GiB exercises both DT address cells. */
	pages[1].pa += 4 * Q3RL_GIB;
	assert(!acquire() && pinned && live == 3);
	/* Separate local staging descriptor; the deployed joint trial is unchanged. */
	record.request.dtb_file_bytes = 698776;
	assert(!q3rl_validate_geometry(&record.request, &layout) && held());
	for (unsigned i = 0; i < 3; i++)
		memset(memory[i], 0xa5, capacity[i]);
	printf("%llu %llu\n", (unsigned long long)layout.initrd_start,
	       (unsigned long long)layout.initrd_end);
	assert(!fflush(stdout));
	if (fault == 4)
		record.phase = JOINT_RELEASED;
	if (fault == 7)
		dma_contiguous_default_area = &other;
	int status = transfer(fault);
	if (fault == 7) {
		assert(status == -EINVAL && image[0] == 0xa5);
		assert(joint_release(&record) == -EBUSY);
		frozen(3);
		return 7;
	}
	if (fault == 4) {
		assert(status == -EINVAL && image[0] == 0xa5);
		return 4;
	}
	assert(held());
	if (fault == 1 || fault == 2)
		assert(status == -EBADMSG);
	if (fault == 3)
		assert(status == -ERANGE);
	if (fault == 5 || fault == 6)
		assert(status == -EIO && image[0] == 0xa5);
	for (unsigned i = 0; i < 3; i++)
		memset(memory[i], 0, layout.slots[i].stage_bytes);
	assert(!joint_release(&record) && !live && !pinned && freed == 3 && !held());
	return status ? 3 : 0;
}
