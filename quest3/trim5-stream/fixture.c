/* Host mock only. Appended to the existing synthetic allocation fixture. */
#include <string.h>
#include <stdlib.h>
#include <unistd.h>
#include <fcntl.h>
#include "stream.c"

static unsigned char scratch[4096];
static unsigned char image[24 << 20], ramdisk[2 << 20], tree[2 << 20];
static unsigned char *const targets[] = {image, ramdisk, tree};
static struct stream_state state;

static void setup(void)
{
	reset();
	pages[1].pa += 4 * Q3RL_GIB;
	assert(!acquire() && handles_valid(&record));
	record.request.dtb_file_bytes = 698776;
	state = (struct stream_state){0};
	assert(!stream_begin(&state, &record));
}

static void negative_tests(void)
{
	for (int fault = 0; fault < 8; fault++) {
		setup();
		switch (fault) {
		case 0: record.pool = &other; break;
		case 1: record.pages[2] = pages + 1; break;
		case 2: record.request.slots[1].start += Q3RL_ALIGN; break;
		case 3: record.request.dtb_file_bytes = 698940; break;
		case 4: assert(!joint_release(&record)); break;
		}
		assert(stream_step(&state, &record, fault == 5 ? STREAM_COPY : STREAM_CHECK,
				   0, fault == 6 ? 4096 : 0, scratch, fault == 7 ? 1 : 4096));
		assert(state.phase == STREAM_STOP && stream_begin(&state, &record));
		if (fault == 0) {
			assert(joint_release(&record) == -EBUSY);
			frozen(3);
		}
	}
	setup();
	while (state.phase == STREAM_CHECK && !state.role) {
		unsigned int n = state.offset < 22643200 ? 22643200 - state.offset : 0;
		stream_step(&state, &record, STREAM_CHECK, 0, state.offset, scratch,
			    n > 4096 ? 4096 : n);
	}
	assert(state.phase == STREAM_STOP && !state.role && state.offset == 24248320);
	assert(!joint_release(&record));
}

static void run_passes(int *fds, int fault)
{
	unsigned int copies = 0, reads = 0;
	setup();
	memset(image, 0xa5, sizeof(image));
	memset(ramdisk, 0xa5, sizeof(ramdisk));
	memset(tree, 0xa5, sizeof(tree));
	while (state.phase >= STREAM_CHECK && state.phase <= STREAM_READ) {
		enum stream_phase phase = state.phase;
		unsigned int i = state.role, off = state.offset;
		const struct q3rl_segment *g = &state.geometry.slots[i];
		size_t n = g->file_bytes > off ? g->file_bytes - off : 0;
		unsigned char *dst = targets[i] + off;

		assert(record.phase == JOINT_HELD && live == 3 && pinned && handles_valid(&record));
		if (n > sizeof(scratch))
			n = sizeof(scratch);
		if (phase == STREAM_READ) {
			if (fault == 3 && i == 0 && !off)
				dst[0] ^= 1;
			if (fault == 4 && i == 1 && off + 4096 == g->stage_bytes)
				dst[4095] ^= 1;
			if (fault == 5 && i == 2 && !off)
				dst[3824] ^= 1;
			n = sizeof(scratch);
			memcpy(scratch, dst, n);
			reads++;
		} else {
			memset(scratch, 0x5a, sizeof(scratch));
			if (n)
				assert(pread(fds[i], scratch, n, off) == (ssize_t)n);
			if (fault == 1 && phase == STREAM_CHECK && i == 2 && !off)
				scratch[3804] ^= 1;
			if (fault == 2 && phase == STREAM_COPY && i == 1 && !off)
				scratch[0] ^= 1;
		}
		if (stream_step(&state, &record, phase, i, off, scratch, n))
			break;
		if (phase == STREAM_COPY) {
			memcpy(dst, scratch, sizeof(scratch));
			copies++;
		}
	}
	if (fault) {
		assert(state.phase == STREAM_STOP);
		assert(state.role == ((unsigned int[]){0,2,1,0,1,2})[fault]);
		assert((fault != 1 || !copies) && (fault > 2 || !reads));
		assert(fault < 3 || (reads && copies == 6237));
	} else {
		assert(state.phase == STREAM_OK && copies == 6237 && reads == copies);
		for (unsigned int i = 0; i < 3; i++) {
			const struct q3rl_segment *g = &state.geometry.slots[i];
			for (size_t j = g->stage_bytes; j < g->allocation_bytes; j++)
				assert(targets[i][j] == 0xa5);
			assert(fwrite(targets[i], 1, g->stage_bytes, stdout) == g->stage_bytes);
		}
		assert(!fflush(stdout));
	}
	assert(record.phase == JOINT_HELD && live == 3 && pinned && handles_valid(&record));
	assert(!joint_release(&record) && !live && !pinned && freed == 3);
}

int main(int argc, char **argv)
{
	int fds[3];
	negative_tests();
	if (argc == 1)
		return 0;
	assert(argc == 4);
	setup();
	for (int i = 0; i < 3; i++) {
		int seals = F_SEAL_WRITE | F_SEAL_GROW | F_SEAL_SHRINK | F_SEAL_SEAL;
		fds[i] = atoi(argv[i + 1]);
		assert(fcntl(fds[i], F_GET_SEALS) == seals);
		assert(lseek(fds[i], 0, SEEK_END) == (off_t)state.geometry.slots[i].file_bytes);
	}
	assert(!joint_release(&record));
	for (int fault = 1; fault <= 5; fault++)
		run_passes(fds, fault);
	run_passes(fds, 0);
	return 0;
}
