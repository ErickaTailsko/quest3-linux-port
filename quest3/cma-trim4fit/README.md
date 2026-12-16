# Fixed 28 MiB CMA trial

**Single authorized trial completed; cma_alloc returned NULL.**
No pages acquired, release not called, no held/pinned residual. Normal unload,
module/endpoint absence and owned remote-file/directory removal confirmed.

Fixed 29,360,128 bytes = 7,168 × 4 KiB pages, base align order 9.
This matches the conservative rounded Image request for the measured trim4.
Separate module/source/O=/M=/runner identity and exclusive consumed guard;
prior trials and their archives remain intact.

CFI, SCS, Full LTO, MODVERSIONS, PAC/BTI and reviewed protections retained.
Tests compile the actual C bodies with mock/UBSan fixtures, verify all three
synthetic aligned positions and out-of-range handling, and reuse artifact/fake
ADB negatives. Release failure retains original core handles/self-reference;
no forced unload, retry endpoint or cleanup after unknown completion.

`build-verification.json` is the offline record.
`runtime-verification.json` records the later NULL, not successful capacity.
No payload/readback/cache/shutdown/handoff. No diagnostic reads after completion.
No automatic new trial or change of size is permitted by the consumed intent.

See [result and diagnostic limits](../../docs/reports/2026-11-30-cma-trim4fit-result.md).
Private evidence: `private-diagnostics/cma-trim4fit-build-01/` and
`private-diagnostics/cma-trim4fit-live-01/`.
