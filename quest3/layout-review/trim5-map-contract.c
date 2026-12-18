// SPDX-License-Identifier: GPL-2.0-only
/* Compile-only assertions for the local arm64 headers. No module or page access. */
#include <linux/mm.h>
#include <asm/sysreg.h>

static_assert(PAGE_SHIFT == 12);
static_assert(IS_ENABLED(CONFIG_KFENCE));
static_assert(IS_ENABLED(CONFIG_ARM64_MTE));
static_assert(MT_NORMAL == 0 && MT_NORMAL_TAGGED == 1);
static_assert(MAIR_ATTR_NORMAL == 0xff && MAIR_ATTR_NORMAL_TAGGED == 0xf0);

/* PTE_NG depends on runtime policy; test only invariant bits. */
static void __used trim5_map_contract(void)
{
	const u64 normal = pgprot_val(PAGE_KERNEL);
	const u64 tagged = pgprot_val(pgprot_tagged(PAGE_KERNEL));
	const u64 required = PTE_SHARED | PTE_WRITE | PTE_PXN | PTE_UXN | PTE_AF;

	BUILD_BUG_ON((normal & PTE_ATTRINDX_MASK) != PTE_ATTRINDX(MT_NORMAL));
	BUILD_BUG_ON((tagged & PTE_ATTRINDX_MASK) != PTE_ATTRINDX(MT_NORMAL_TAGGED));
	BUILD_BUG_ON((normal ^ tagged) & ~PTE_ATTRINDX_MASK);
	BUILD_BUG_ON((tagged & required) != required);
	BUILD_BUG_ON(tagged & PTE_RDONLY);
}
