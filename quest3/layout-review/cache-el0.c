// SPDX-License-Identifier: GPL-2.0-only
/* A single Linux AArch64 userspace sample. No cache maintenance or addresses. */
#include <asm/hwcap.h>
#include <errno.h>
#include <stdio.h>
#include <sys/auxv.h>

int main(void)
{
	unsigned long caps, ctr;
	unsigned int dmin, cwg;

	errno = 0;
	caps = getauxval(AT_HWCAP2);
	if (errno)
		return 1;
	__asm__ volatile("mrs %0, ctr_el0" : "=r"(ctr));
	dmin = (ctr >> 16) & 15;
	cwg = (ctr >> 24) & 15;
	if (!ctr || cwg > 9 || dmin > 9 || (cwg && cwg < dmin))
		return 2;
	/* CWG=0 reports no information; never substitute a measured size. */
	if (printf("schema=1 scope=el0 dmin_bytes=%u cwg_bytes=%u mte_hwcap=%u\n",
		   4U << dmin, cwg ? 4U << cwg : 0, !!(caps & HWCAP2_MTE)) < 0)
		return 3;
	return fflush(stdout) ? 3 : 0;
}
