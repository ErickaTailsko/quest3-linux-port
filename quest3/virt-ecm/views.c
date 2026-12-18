// SPDX-License-Identifier: GPL-2.0-only
/* Virtual tmpfs views. Optional read-only compressed diagnostic archive. */
#include <err.h>
#include <errno.h>
#include <asm/hwcap.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/auxv.h>
#include <unistd.h>

#define PAGE 4096
static const struct {
	const char *path;
	size_t bytes, pages;
} spans[] = {
	{"/tmp/Image.view", 22643200, 5920},
#ifdef DIAGNOSTIC_BYTES
	{"/tmp/initrd.view", DIAGNOSTIC_BYTES, (DIAGNOSTIC_BYTES + PAGE - 1) / PAGE},
#else
	{"/tmp/initrd.view", 595037, 146},
#endif
	{"/tmp/dtb.view", 698776, 171},
};

static void check_flags(const char *path, int tagged)
{
	FILE *maps = fopen("/proc/self/smaps", "r");
	char line[1024];
	int selected = 0, rw = 0, ro = 0;
	if (!maps)
		err(1, "smaps");
	while (fgets(line, sizeof(line), maps)) {
		if (strstr(line, path))
			selected = 1;
		if (!selected || strncmp(line, "VmFlags:", 8))
			continue;
		selected = 0;
		int read = 0, write = 0, shared = 0, mt = 0, exec = 0;
		for (char *s = strtok(line + 8, " \n"); s; s = strtok(NULL, " \n")) {
			read |= !strcmp(s, "rd");
			write |= !strcmp(s, "wr");
			shared |= !strcmp(s, "sh");
			mt |= !strcmp(s, "mt");
			exec |= !strcmp(s, "ex");
		}
		if (!read || !shared || exec || mt != tagged)
			errx(1, "unexpected VMA flags");
		rw += write;
		ro += !write;
	}
	if (ferror(maps) || fclose(maps) || rw != 1 || ro != 1)
		errx(1, "incomplete mapping pair");
}

static void request_mte(void *view, size_t length, int prot, int supported)
{
	int rc = mprotect(view, length, prot | PROT_MTE);
	if (supported ? rc != 0 : (rc != -1 || errno != EINVAL))
		errx(1, "unexpected PROT_MTE result");
}

int main(int argc, char **argv)
{
	int probe = argc == 2 && !strcmp(argv[1], "--attributes");
	if (argc != 1 && !probe)
		errx(1, "unknown mode");
	errno = 0;
	int mte = !!(getauxval(AT_HWCAP2) & HWCAP2_MTE);
	if (errno)
		err(1, "auxv");
	if (sysconf(_SC_PAGESIZE) != PAGE)
		errx(1, "unexpected page size");
	for (size_t i = 0; i < sizeof(spans) / sizeof(spans[0]); i++) {
		size_t length = spans[i].pages * PAGE;
		int fd = open(spans[i].path, O_CREAT | O_EXCL | O_RDWR, 0600);
		if (fd < 0 || ftruncate(fd, length))
			err(1, "create view");
		unsigned char *writer = mmap(NULL, length, PROT_WRITE | PROT_READ, MAP_SHARED, fd, 0);
		const unsigned char *reader = mmap(NULL, length, PROT_READ, MAP_SHARED, fd, 0);
		if (writer == MAP_FAILED || reader == MAP_FAILED || writer == reader)
			err(1, "map views");
		if (probe) {
			check_flags(spans[i].path, 0);
			request_mte(writer, length, PROT_READ | PROT_WRITE, mte);
			request_mte((void *)reader, length, PROT_READ, mte);
			check_flags(spans[i].path, mte);
		}
		memset(writer, 0xa5, length);
		if (reader[length - 1] != 0xa5)
			errx(1, "initial fill");
#ifdef DIAGNOSTIC_BYTES
		if (i == 1) {
			FILE *src = fopen("/diagnostic.gz", "rb");
			if (!src || fread(writer, 1, spans[i].bytes, src) != spans[i].bytes ||
			    fgetc(src) != EOF || ferror(src) || fclose(src))
				errx(1, "unexpected diagnostic length");
			printf("vm-archive: bytes=%zu\n", spans[i].bytes);
			if (fflush(stdout))
				err(1, "archive length report");
		} else
#endif
		{
			for (size_t j = 0; j < spans[i].bytes; j++)
				writer[j] = (uint32_t)(((i + 1) << 24) | (j / PAGE)) >> (8 * (j % 4));
		}
		memset(writer + spans[i].bytes, 0, length - spans[i].bytes);
		if (memcmp(writer, reader, length))
			errx(1, "changed view");
		/* Save only after checking that the read-only view sees a tail mutation. */
		volatile const unsigned char *last = reader + length - 1;
		volatile unsigned char *tail = writer + length - 1;
		*tail = 0x5a;
		if (*last != 0x5a)
			errx(1, "missing tail mutation");
		*tail = 0;
		if (*last || munmap(writer, length) || munmap((void *)reader, length) || close(fd))
			errx(1, "view finalization");
	}
	if (probe)
		printf("vm-attrs: hwcap=%d protect=%s tagged=%d rw=3 ro=3 exec=0\n",
		       mte, mte ? "ok" : "EINVAL", mte * 6);
	return 0;
}
