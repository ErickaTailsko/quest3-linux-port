// SPDX-License-Identifier: GPL-2.0-only
/* QEMU: synchronize six userspace readers without CPU hotplug. */
#define _GNU_SOURCE
#include <err.h>
#include <fcntl.h>
#include <sched.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>

enum { N = 6 };

/* BusyBox opens Image.view on the first free descriptor. Identify it by
 * inode before and after sampling fdinfo, not by descriptor number alone. */
static long position(pid_t pid, const struct stat *image)
{
	char path[80], info[80];
	struct stat descriptor;
	snprintf(path, sizeof(path), "/proc/%d/fd/3", pid);
	snprintf(info, sizeof(info), "/proc/%d/fdinfo/3", pid);
	if (stat(path, &descriptor) || descriptor.st_dev != image->st_dev ||
	    descriptor.st_ino != image->st_ino)
		return -1;
	FILE *fp = fopen(info, "r");
	long pos;
	if (!fp || fscanf(fp, "pos: %ld", &pos) != 1 || fclose(fp) ||
	    stat(path, &descriptor) || descriptor.st_dev != image->st_dev ||
	    descriptor.st_ino != image->st_ino || pos < 0 || pos >= image->st_size)
		errx(1, "unstable Image reader");
	return pos;
}

int main(int argc, char **argv)
{
	int overlap = argc == 2 && !strcmp(argv[1], "--overlap");
	if (argc != 1 && !overlap)
		errx(1, "unexpected reader mode");
	int ready[2], start[2], output[N][2];
	pid_t children[N];
	alarm(35);
	if (pipe(ready) || pipe(start))
		err(1, "barrier");
	for (int i = 0; i < N; ++i) {
		if (pipe(output[i]) || (children[i] = fork()) < 0)
			err(1, "reader");
		if (!children[i]) {
			if (overlap) {
				close(STDIN_FILENO);
				if (open("/dev/null", O_RDONLY) != STDIN_FILENO)
					err(1, "reader stdin");
			}
			cpu_set_t mask;
			CPU_ZERO(&mask);
			CPU_SET(i, &mask);
			close(ready[0]);
			close(start[1]);
			char token;
			if (sched_setaffinity(0, sizeof(mask), &mask) || sched_getcpu() != i ||
			    write(ready[1], "R", 1) != 1 || read(start[0], &token, 1) != 1 ||
			    token != 'S' || sched_getcpu() != i || dup2(output[i][1], 1) != 1)
				errx(1, "reader affinity or barrier");
			execl("/bin/busybox", "busybox", "sha256sum", "/tmp/Image.view",
			      "/tmp/initrd.view", "/tmp/dtb.view", (char *)NULL);
			err(1, "sha256sum");
		}
		close(output[i][1]);
	}
	close(ready[1]);
	close(start[0]);
	for (int i = 0; i < N; ++i) {
		char token;
		if (read(ready[0], &token, 1) != 1 || token != 'R')
			errx(1, "missing reader");
	}
	if (write(start[1], "SSSSSS", N) != N)
		err(1, "release");
	close(start[1]);
	if (overlap) {
		struct stat image;
		long before[N], minimum = 0;
		if (stat("/tmp/Image.view", &image))
			err(1, "Image");
		for (int i = 0; i < N; ++i) {
			for (int j = 0; j < 500; ++j) {
				before[i] = position(children[i], &image);
				if (before[i] > 0)
					break;
				usleep(1000);
			}
			if (before[i] <= 0)
				errx(1, "no Image reader progress");
		}
		/* The parent supplied a connected virtual ECM socket on fd 0. */
		unsigned char block[4096];
		for (int i = 0; i < 16; i++) {
			memset(block, i, sizeof(block));
			for (size_t pos = 0; pos < sizeof(block);) {
				ssize_t n = write(STDIN_FILENO, block + pos, sizeof(block) - pos);
				if (n <= 0)
					err(1, "ECM sample");
				pos += n;
			}
		}
		char ack;
		if (read(STDIN_FILENO, &ack, 1) != 1 || ack != 'V')
			errx(1, "unverified ECM sample");
		for (int i = 0; i < N; ++i) {
			long delta = position(children[i], &image) - before[i];
			if (delta <= 0 || waitpid(children[i], NULL, WNOHANG) != 0)
				errx(1, "no Image progress across ECM sample");
			if (!i || delta < minimum)
				minimum = delta;
		}
		printf("vm-overlap: verified=65536 advanced=6 minimum=%ld\n", minimum);
	}
	for (int i = 0; i < N; ++i) {
		int status;
		if (waitpid(children[i], &status, 0) != children[i] ||
		    !WIFEXITED(status) || WEXITSTATUS(status))
			errx(1, "reader failed");
		FILE *pipe_in = fdopen(output[i][0], "r");
		char line[128];
		if (!pipe_in)
			err(1, "reader output");
		for (int j = 0; j < 3; ++j) {
			if (!fgets(line, sizeof(line), pipe_in) || !strchr(line, '\n'))
				errx(1, "short result");
			printf("vm-reader: cpu=%d %s", i, line);
			if (fflush(stdout))
				err(1, "report");
		}
		if (fgetc(pipe_in) != EOF || ferror(pipe_in) || fclose(pipe_in))
			errx(1, "unexpected output");
	}
	return 0;
}
