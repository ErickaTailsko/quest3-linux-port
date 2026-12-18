// SPDX-License-Identifier: GPL-2.0-only
/* QEMU guest only. Separate the emulated CDC host from the gadget's IP stack. */
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <err.h>
#include <fcntl.h>
#include <linux/rtnetlink.h>
#include <net/if.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/utsname.h>
#include <sys/wait.h>
#include <unistd.h>

#define CHECK(x) do { if (!(x)) err(1, "%s", #x); } while (0)
#define MAX_LOG (1024 * 1024)

static void move_peer(unsigned int index, pid_t pid)
{
	struct {
		struct nlmsghdr header;
		struct ifinfomsg link;
		struct rtattr attr;
		int ns_pid;
	} request = {
		.header = { .nlmsg_len = sizeof(request), .nlmsg_type = RTM_NEWLINK,
			    .nlmsg_flags = NLM_F_REQUEST | NLM_F_ACK, .nlmsg_seq = 1 },
		.link = { .ifi_index = index },
		.attr = { .rta_type = IFLA_NET_NS_PID, .rta_len = RTA_LENGTH(sizeof(int)) },
		.ns_pid = pid
	};
	struct sockaddr_nl kernel = { .nl_family = AF_NETLINK };
	struct {
		struct nlmsghdr header;
		struct nlmsgerr status;
		char extra[512];
	} reply;
	int fd = socket(AF_NETLINK, SOCK_RAW, NETLINK_ROUTE);
	CHECK(fd >= 0);
	CHECK(sendto(fd, &request, sizeof(request), 0, (void *)&kernel,
		     sizeof(kernel)) == sizeof(request));
	CHECK(recv(fd, &reply, sizeof(reply), 0) >= (ssize_t)NLMSG_LENGTH(sizeof(reply.status)));
	CHECK(reply.header.nlmsg_seq == 1 && reply.header.nlmsg_type == NLMSG_ERROR);
	if (reply.status.error)
		errx(1, "namespace move: %d", reply.status.error);
	close(fd);
}

static void copy_log(int from, int to)
{
	char buf[4096];
	ssize_t n;
	size_t total = 0;
	while ((n = read(from, buf, sizeof(buf))) > 0) {
		total += n;
		if (total > MAX_LOG)
			errx(1, "oversize log");
		for (ssize_t i = 0; i < n;) {
			ssize_t sent = write(to, buf + i, n - i);
			CHECK(sent > 0);
			i += sent;
		}
	}
	CHECK(n == 0);
	if (total < 4096)
		errx(1, "short log");
	printf("vm-ecm: transferred=%zu\n", total);
}

static void expect(int fd, char wanted)
{
	char c;
	CHECK(read(fd, &c, 1) == 1 && c == wanted);
}

static void wait_ok(pid_t child)
{
	int status;
	CHECK(waitpid(child, &status, 0) == child);
	if (!WIFEXITED(status) || WEXITSTATUS(status))
		errx(1, "child failed: %d", status);
}

static void concurrent_readers(int client)
{
	pid_t worker = fork();
	CHECK(worker >= 0);
	if (!worker) {
		int report = open("/tmp/source.log", O_WRONLY | O_APPEND);
		CHECK(report >= 0);
		CHECK(dup2(report, STDOUT_FILENO) == STDOUT_FILENO);
		CHECK(dup2(client, STDIN_FILENO) == STDIN_FILENO);
		close(report);
		close(client);
		execl("/readers", "readers", "--overlap", (char *)NULL);
		err(1, "readers");
	}
	wait_ok(worker);
}

static void receiver(int sync, const char *iface, struct sockaddr_in addr, int overlap)
{
	CHECK(unshare(CLONE_NEWNET) == 0);
	CHECK(write(sync, "N", 1) == 1);
	expect(sync, 'M');
	pid_t config = fork();
	CHECK(config >= 0);
	if (!config) {
		execl("/bin/busybox", "busybox", "ifconfig", iface, "10.42.0.1",
		      "netmask", "255.255.255.0", "up", (char *)NULL);
		err(1, "ifconfig");
	}
	wait_ok(config);
	int server = socket(AF_INET, SOCK_STREAM, 0);
	CHECK(server >= 0);
	CHECK(bind(server, (void *)&addr, sizeof(addr)) == 0);
	CHECK(listen(server, 1) == 0);
	CHECK(write(sync, "L", 1) == 1);
	socklen_t len = sizeof(addr);
	int peer = accept(server, (void *)&addr, &len);
	CHECK(peer >= 0 && addr.sin_addr.s_addr == inet_addr("10.42.0.2"));
	if (overlap) {
		unsigned char block[4096];
		for (int i = 0; i < 16; ++i) {
			CHECK(recv(peer, block, sizeof(block), MSG_WAITALL) == sizeof(block));
			for (size_t j = 0; j < sizeof(block); ++j)
				if (block[j] != i)
					errx(1, "incorrect ECM sample");
		}
		CHECK(write(peer, "V", 1) == 1);
	}
	int file = open("/tmp/received.log", O_CREAT | O_EXCL | O_WRONLY, 0600);
	CHECK(file >= 0);
	copy_log(peer, file);
	CHECK(close(file) == 0);
	CHECK(write(peer, "A", 1) == 1);
	close(peer);
	close(server);
}

/* Export the received file, not the sender's buffer, to the QEMU serial port. */
static void export_receipt(void)
{
	unsigned char buf[64];
	unsigned int offset = 0;
	FILE *file = fopen("/tmp/received.log", "rb");
	CHECK(file != NULL);
	size_t count;
	while ((count = fread(buf, 1, sizeof(buf), file))) {
		if (offset + count > MAX_LOG)
			errx(1, "oversize receipt");
		printf("vm-rx:%08x:", offset);
		for (size_t i = 0; i < count; i++)
			printf("%02x", (unsigned int)buf[i]);
		putchar('\n');
		offset += count;
	}
	CHECK(!ferror(file) && fclose(file) == 0);
	CHECK(fflush(stdout) == 0);
}

int main(int argc, char **argv)
{
	struct utsname uts;
	int overlap = argc == 3 && !strcmp(argv[2], "--overlap");
	if ((argc != 2 && !overlap) || uname(&uts) || strcmp(uts.release, "5.10.246-gd7102a837402-q3-virt-ecm3")
	    || access("/sys/class/udc/dummy_udc.0", F_OK) || !strcmp(argv[1], "usb0"))
		errx(1, "expected isolated virtual USB fixture");
	unsigned int index = if_nametoindex(argv[1]);
	CHECK(index != 0);
	struct sockaddr_in addr = { .sin_family = AF_INET, .sin_port = htons(4242),
				    .sin_addr.s_addr = inet_addr("10.42.0.1") };
	int sync[2];
	CHECK(socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0, sync) == 0);
	pid_t child = fork();
	CHECK(child >= 0);
	alarm(overlap ? 40 : 15);
	if (!child) {
		close(sync[0]);
		receiver(sync[1], argv[1], addr, overlap);
		return 0;
	}
	close(sync[1]);
	expect(sync[0], 'N');
	move_peer(index, child);
	if (if_nametoindex(argv[1]))
		errx(1, "CDC peer still local");
	CHECK(write(sync[0], "M", 1) == 1);
	expect(sync[0], 'L');
	int client = socket(AF_INET, SOCK_STREAM, 0);
	CHECK(client >= 0);
	CHECK(setsockopt(client, SOL_SOCKET, SO_BINDTODEVICE, "usb0", sizeof("usb0")) == 0);
	CHECK(connect(client, (void *)&addr, sizeof(addr)) == 0);
	if (overlap)
		concurrent_readers(client);
	int log = open("/tmp/source.log", O_RDONLY);
	CHECK(log >= 0);
	copy_log(log, client);
	CHECK(shutdown(client, SHUT_WR) == 0);
	expect(client, 'A');
	wait_ok(child);
	export_receipt();
	return 0;
}
