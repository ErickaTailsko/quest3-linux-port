// SPDX-License-Identifier: GPL-2.0-only
/* Fixed local PTY dialogue in the isolated QEMU initramfs. */
#define _GNU_SOURCE
#include <err.h>
#include <errno.h>
#include <pty.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <unistd.h>

/* Exercise the BusyBox allocator itself over a local socketpair. The only
 * program launched by telnetd is uname; no listener or interactive login. */
static void allocator(int legacy)
{
	int sockets[2], status;
	struct sockaddr_un addr = { .sun_family = AF_UNIX, .sun_path = "/dev/log" };
	int log = socket(AF_UNIX, SOCK_DGRAM | SOCK_CLOEXEC, 0);
	if (log < 0 || bind(log, (struct sockaddr *)&addr, sizeof(addr)) ||
	    socketpair(AF_UNIX, SOCK_STREAM, 0, sockets))
		err(1, "local sockets");
	pid_t child = fork();
	if (child < 0)
		err(1, "fork");
	if (!child) {
		alarm(4);
		close(sockets[0]);
		if (dup2(sockets[1], 0) != 0 || dup2(sockets[1], 1) != 1)
			err(1, "dup2");
		close(sockets[1]);
		execl("/bin/busybox", "busybox", "telnetd", "-i", "-l", "/bin/uname", (char *)NULL);
		err(1, "telnetd");
	}
	close(sockets[1]);
	char buf[2048];
	size_t used = 0;
	while (used < sizeof(buf)) {
		ssize_t n = read(sockets[0], buf+used, sizeof(buf)-used);
		if (n < 0)
			err(1, "local dialogue");
		if (!n)
			break;
		used += n;
	}
	close(sockets[0]);
	if (waitpid(child, &status, 0) != child || !WIFEXITED(status) || used == sizeof(buf))
		errx(1, "unexpected local session end");
	if (legacy) {
		ssize_t n = recv(log, buf, sizeof(buf), MSG_DONTWAIT);
		const char failure[] = "can't find free pty";
		if (used || WEXITSTATUS(status) != 1 || n <= 0 || !memmem(buf, n, failure, sizeof(failure)-1))
			errx(1, "missing legacy PTY failure");
	} else if (WEXITSTATUS(status) || !memmem(buf, used, "Linux\r\n", 7)) {
		errx(1, "missing uname response (status=%d bytes=%zu)", WEXITSTATUS(status), used);
	}
	close(log);
	if (unlink(addr.sun_path))
		err(1, "local log");
}

int main(int argc, char **argv)
{
	int master, status;
	char output[4096];
	size_t used = 0;
	const char input[] = "test -t 0 && test -t 1 && test -t 2 || exit 1\n"
			     "printf 'vm-%s:%s\\n' pty \"$(uname -r)\"\nexit 37\n";
	const char expected[] = "vm-pty:5.10.246-gd7102a837402-q3-usb-trim5\r\n";
	alarm(5);
	if (argc != 2 || (strcmp(argv[1], "legacy") && strcmp(argv[1], "devpts")))
		errx(1, "expected VM PTY mode");
	allocator(!strcmp(argv[1], "legacy"));
	pid_t pid = forkpty(&master, NULL, NULL, NULL);
	if (pid < 0)
		err(1, "forkpty");
	if (!pid) {
		alarm(4);
		execl("/bin/sh", "sh", "-i", (char *)NULL);
		err(1, "sh");
	}
	if (write(master, input, sizeof(input)-1) != sizeof(input)-1)
		err(1, "write");
	for (;;) {
		if (used == sizeof(output)-1)
			errx(1, "oversize transcript");
		ssize_t n = read(master, output + used, sizeof(output)-1-used);
		if (!n || (n < 0 && errno == EIO))
			break;
		if (n < 0)
			err(1, "read");
		used += n;
	}
	output[used] = '\0';
	close(master);
	char *reply = strstr(output, expected);
	if (waitpid(pid, &status, 0) != pid || !WIFEXITED(status) || WEXITSTATUS(status) != 37 ||
	    !reply || strstr(reply+1, expected) || strstr(output, "job control turned off"))
		errx(1, "unexpected PTY dialogue");
	return 0;
}
