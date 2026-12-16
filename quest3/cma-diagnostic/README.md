# CMA diagnostic — real trace captured; source-specific bitmap refusal identified

**Attempt 05 completed with NULL and three valid events: start/finish/info.**
No busy-retry or ACR failure counters. Reviewing all ACR returns in this source
identifies the immediate refusal as no bitmap window satisfying 7,168 pages,
align=9, before ACR. This is a source-dependent inference, not raw bitmap or
full stock-binary proof, and does not identify the holder or the old-boot causes.
Callbacks detached/drained, normal unload and remote cleanup confirmed.
See [result and causal limits](../../docs/reports/2026-12-04-cma-diagnostic-bitmap-result.md).

The separate fixed instrumented 28 MiB module is implemented, built against
stock and checked. Attempt 01 stopped at `offline` ADB. After reconnection,
fresh attempts 02 and 03 passed device enumeration, then timed out during `su -c id`;
remote completions remain unknown. Attempt 03 was explicitly requested by the
user, not an automatic retry. No subsequent ADB command, transfer, insertion,
callback registration or allocation was requested. Fresh attempt 04 confirmed
root/kernel/config but stopped at an exact FDT hash mismatch in a new boot.
No subsequent device calls in that attempt; 21 existing local DTBs did not match.
A separately authorized bounded capture has now succeeded: only the RPC queue
capability IDs/unit-address differ, with memory/CMA and other nodes identical.
No anchor change/load occurred under capture-only consent. After subsequent
explicit consent, the diagnostic runner pinned the new exact hash for attempt 05;
the prior raw hash remains rejected. All five attempts/guards are
closed; do not resume, poll, clean up or automatically retry after unknown completion.
The exact cause of the earlier NULL results is still unknown.

`q3_cma_diag.c` and `observer.h` implement four typed native trace callbacks,
filtered to the task of the single fixed 7,168-page, align=9 request. Callbacks
are core-resident, nonblocking and bounded to 64 accepted events, with no PFN
retention/reporting. Partial registration and detach failures preserve core
self-reference; normal cleanup requires reverse unregister and SRCU/RCU drain.
No new __nocfi, private CMA access, payload or size/GFP changes.

`runner.py` pins the exact artifact and anchors, extends the strict allocation
report with trace lifecycle/counters, and blocks cleanup on residual callbacks.
`build-verification.json` records 35 versioned imports and compile/ELF checks,
not runtime validation. Attempt 05 subsequently exercised normal registration,
own-task capture, detach/drain and unload, not every error path on hardware.
The later result is separately recorded in `runtime-verification.json`.

`classify.py` classifies a future sanitized single-call receipt, assuming its
provenance and capture facts have independently been established. It does not
authenticate an artifact, token, callback, unregister result or grace period.
The supported hypothetical request remains fixed at 7,168 pages, align=9.

- Positive isolation/migration/test counters identify encountered failure stages.
- A busy-retry event proves an ACR candidate returned EBUSY in this source.
- Earlier failures can coexist with eventual success.
- NULL with zero counters is **unresolved**, never proof of bitmap exhaustion.
- Missing/order-conflicting/overflowed events or incomplete detach/drain reject.
- Empty standard-event capture remains unknown, not a specific early errno.

`lifetime.py` models pin/register/deactivate/reverse-detach/drain/unpin and
partial-registration failure. It performs no kernel operation and proves no
actual grace period, memory ordering or execution context.

Run `python3 quest3/cma-diagnostic/test-classify.py` from the repository root.
It covers both host models. Actual C/UBSan, fake-ADB and artifact-negative
groups are also registered. Full suite: 95 host groups; the real trace is
separate evidence, not an extra host-test group. `test-cma-null-paths.py` covers
the actual allocator C body and the source-audit-dependent inference.

Review and future implementation gates:
[`2026-11-30-cma-trace-diagnostic-review.md`](../../docs/reports/2026-11-30-cma-trace-diagnostic-review.md).
Build and stopped preflight:
[`2026-11-30-cma-diagnostic-offline-preflight.md`](../../docs/reports/2026-11-30-cma-diagnostic-offline-preflight.md).
Latest stop and required user intervention:
[`2026-11-30-cma-diagnostic-root-timeout.md`](../../docs/reports/2026-11-30-cma-diagnostic-root-timeout.md).
Latest stop:
[`2026-11-30-cma-diagnostic-new-boot-dtb.md`](../../docs/reports/2026-11-30-cma-diagnostic-new-boot-dtb.md).
Authorized capture/comparison:
[`2026-11-30-dtb-second-boot-comparison.md`](../../docs/reports/2026-11-30-dtb-second-boot-comparison.md).
