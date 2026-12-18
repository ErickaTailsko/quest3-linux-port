// SPDX-License-Identifier: GPL-2.0-only
/* QEMU fixture: ordinary Linux file writes and exec, no writable code mapping. */
#define _GNU_SOURCE
#include <err.h>
#include <fcntl.h>
#include <sched.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>

#ifdef MARKER
int main(void)
{
	return MARKER;
}
#else
#define TARGET "/tmp/exec-check"

static void pin(int cpu)
{
	cpu_set_t mask;
	CPU_ZERO(&mask);
	CPU_SET(cpu, &mask);
	if (sched_setaffinity(0, sizeof(mask), &mask) || sched_getcpu() != cpu)
		err(1, "pin virtual CPU");
}

int main(void)
{
	struct stat initial;
	static const int writers[] = {0, 0, 1, 1};
	int fd = open(TARGET, O_CREAT | O_EXCL | O_WRONLY, 0700);
	if (fd < 0 || fstat(fd, &initial) || close(fd))
		err(1, "create target");
	for (unsigned int i = 0; i < 4; ++i) {
		int cpu = writers[i];
		pin(cpu);
		int src = open(i % 2 ? "/marker-b" : "/marker-a", O_RDONLY);
		fd = open(TARGET, O_WRONLY);
		struct stat original, current;
		if (src < 0 || fd < 0 || fstat(src, &original) || fstat(fd, &current))
			err(1, "open fixture");
		if (initial.st_ino != current.st_ino || initial.st_dev != current.st_dev ||
		    (i && current.st_size != original.st_size))
			errx(1, "changed target");
		char buf[4096];
		ssize_t n;
		while ((n = read(src, buf, sizeof(buf))) > 0)
			if (write(fd, buf, n) != n)
				err(1, "write target");
		if (n || close(fd) || lseek(src, 0, SEEK_SET))
			err(1, "finish target");
		fd = open(TARGET, O_RDONLY);
		char actual[4096];
		while ((n = read(src, buf, sizeof(buf))) > 0)
			if (read(fd, actual, n) != n || memcmp(actual, buf, n))
				errx(1, "readback mismatch");
		if (n || read(fd, actual, 1) || close(fd) || close(src))
			errx(1, "readback incomplete");
		pid_t child = fork();
		if (child < 0)
			err(1, "fork");
		if (!child) {
			pin(1 - cpu);
			execl(TARGET, TARGET, (char *)NULL);
			_exit(127);
		}
		int status;
		if (waitpid(child, &status, 0) != child || !WIFEXITED(status))
			errx(1, "child failed");
		int code = WEXITSTATUS(status);
		if (code != (i % 2 ? 43 : 42))
			errx(1, "wrong program result");
		printf("vm-exec: step=%u writer=%d runner=%d result=%d\n", i, cpu, 1 - cpu, code);
		if (fflush(stdout))
			err(1, "report");
	}
	return 0;
}
#endif
