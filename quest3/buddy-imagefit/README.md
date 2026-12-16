# Experimental adjacent-buddy allocator core

**Implemented and host-tested; compile-only ARM64 core. Not a loadable module,
hardware-validated allocator, retained destination or boot path.**

The stock per-call buddy limit is 4 MiB. Seven independently granted order-10
blocks can nevertheless form a 28 MiB physically contiguous union **if** their
returned physical ranges are adjacent. This core tries at most seven fixed-size
allocations once, with GFP_KERNEL | __GFP_NORETRY | __GFP_NOWARN. It never asks
for an address, retries a failed allocation or changes size.

Every original handle is retained separately. Sorting addresses does not
reorder handles. A gap rejects the transaction and releases only its own
blocks with their original order. A contiguous union remains held until the
explicit release function. Never free it as an order-13 allocation or one ACR
range. This code does not write/read payload, map a destination, publish cache
or change a driver.

Caller contract: one zero-initialized **core-storage** record for one attempt,
serialized calls, no reset/retry, and storage retained while self_ref is true.
The caller must also retain its own execution lifetime while the core drops
the ownership self-reference (intended future use: a one-shot module init).
This is not an unload-safe arbitrary sysfs callback or exported callable API.
Malformed/duplicate ownership freezes with the module self-reference retained.
There is no forced-unload/recovery endpoint or callback.

`test-core.py` compiles the actual C bodies with host doubles and UBSan:
5,040 return permutations, each partial failure, gaps, misalignment, overflow,
duplicate handles/addresses, damaged release list, pin failure, unsupported
page/MAX_ORDER profiles and repeated calls.

`core-verification.json` records compilation against the protected stock
headers in separate O/M directories. LLVM IR and flags are checked, **not**
linked-module CRCs, final instructions, real-time bounds or target success.

Next gates: integrate a separately named one-shot experiment, test its
report/controller/error paths, link/inspect its protected ELF and review a
bounded transaction (maximum seven calls, immediate release, no payload).
No device operation or CMA-policy replacement is authorized by this artifact.

Subsequent work implemented that one-shot wrapper and its runner in the separate
`../buddy-imagefit-trial/` directory, with a protected linked module and offline
checks. This original core and compile-only evidence remain unchanged. The
hardware transaction still needs specific consent; no target grant is observed.

See [implementation and limits](../../docs/reports/2026-12-04-buddy-imagefit-core.md).
