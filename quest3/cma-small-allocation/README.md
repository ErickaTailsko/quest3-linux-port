# Fixed small CMA experiment — artifact and one-shot runner

**One real fixed 2 MiB trial completed: allocation/release and cleanup confirmed.**
The exact artifact and checks are recorded in
[`build-verification.json`](build-verification.json) and the
[build report](../../docs/reports/2026-11-27-cma-small-allocation-arm64-build.md).
The narrow hardware result is recorded in
[`runtime-verification.json`](runtime-verification.json) and the
[real trial report](../../docs/reports/2026-11-30-cma-small-live-result.md).
It does not establish 32 MiB capacity, long-term retention, cache publication
or boot readiness. A separate one-shot runner is implemented;
its first authorized preflight stopped at an empty ADB device list, before root
checks, transfer or insertion. See the
[runner/preflight record](../../docs/reports/2026-11-30-cma-small-runner-preflight.md).
The next explicitly scoped preflight found the device and confirmed existing
root/kernel/config, but stopped at a changed DT hash, still before transfer/load.
See the [DT mismatch record](../../docs/reports/2026-11-30-cma-small-preflight-dtb-mismatch.md).
An authorized bounded capture has now located the difference: only RM message
queue capability IDs and the corresponding unit-address; all memory/CMA nodes
and other properties match. The runner pins the newly reviewed **exact raw hash**
in [`dtb-anchor-review.json`](dtb-anchor-review.json); it does not normalize DTs.
See the [comparison](../../docs/reports/2026-11-30-dtb-anchor-comparison.md).
This is a separate implementation of the
[reviewed experiment plan](../../docs/reports/2026-11-27-cma-small-allocation-experiment-plan.md),
not a change to the identity query, cache leaf, supervisor or loader.
Loading it is an effectful device operation, not read-only collection.
The prior one-shot intents and the completed trial are closed and retained;
they are not standing permission to repeat the CLI, increase the size or bypass
consumed authorization records.

## Implemented source

`q3_cma_small.c` refuses by default. A future separately authorized insertion
would require `run_once` and a 32-character lowercase hex intent token.
Neither is deployment approval or an authentication mechanism.

- Requires the reviewed static-DT ARM64 configuration and protections, normal
  module refcount/unload support, and no forced unload.
- Checks the expected default pool's descriptor/name/pointer identity using
  public APIs, without reading private CMA fields. This is not a lifetime pin.
- Creates the report infrastructure before CMA. Reads return EAGAIN until the
  immutable report is published using release/acquire ordering.
- Pins its own module before a **single external cma_alloc call**: 512 pages,
  alignment order 9, GFP_KERNEL | __GFP_NORETRY | __GFP_NOWARN.
- Does not touch allocated contents. Checks returned physical alignment and
  containment using page metadata and the validated descriptor.
- Releases immediately with original area/page/count, including when returned
  range metadata fails validation. No deliberate hold/sleep, payload, cache
  instruction, buddy allocation, shutdown or handoff.
- NULL is a known API failure, not an observed detailed errno. A loaded module
  with an available report is not necessarily a successful allocation.
- If release returns false, retains the original handles in **core memory**
  and its self-reference. Normal unload is blocked; exit never retries release.
  Forced removal is not a recovery mechanism and is prohibited.
- If formatting fails after unsuccessful release, init still returns success
  to retain core state; the report remains unavailable/EAGAIN and the module
  remains pinned. Returning an init error there would lose the handles.
  There is deliberately no recovery/unpin/release endpoint.

The core module-reference mechanism is based on the local
`kernel/module.c:1133–1150` and `include/linux/module.h:576–579`; it is not
proof of compiled ARM64 behavior or protection from arbitrary external code.
Pins do not retain task stacks, all mappings, or the CMA pool itself.

CMA can migrate/reclaim, take locks and retry internally. The flags do **not**
guarantee a hard deadline or only one internal attempt. A transport timeout
must freeze further commands, including reads/unload/delete; it does not cancel
the operation already running, which may continue to release on its own.

## Host regression

```sh
python3 quest3/cma-small-allocation/test-small.py
python3 quest3/cma-small-allocation/test-runner.py
```

The test compiles extracted **actual C bodies** with a host compiler and UBSan
against fake kernel objects/APIs; outputs stay under private-diagnostics and
temporary test files are removed normally. It does not preprocess kernel
headers, invoke Kbuild, execute AArch64 bytes, call ADB or touch physical RAM.

Covered: default refusal, tokens/platform, descriptor and identity failures,
setup/pin failures, exact count/alignment/GFP, NULL, valid/bad returned ranges,
original-handle release, false release/self-pin, init-formatting errors, read
while processing, immutable repeat reads and no release from exit.
The mock module loader's refcount behavior is an explicit assumption, not a
runtime test of Linux unload. Concurrency/memory ordering are reviewed in source,
not demonstrated by the sequential mocks.

## Gates still open

The first stock ARM64 build used new isolated preparation/source directories.
Its 29 versioned imports match supplied stock CRCs/providers, and recorded flags
preserve protections. The verifier also checks linked marker/call-site/storage
consistency; it does not prove all instruction paths or runtime refcount behavior.
The artifact remains private/local. Its first real trial exercised only the
normal 2 MiB acquire/release/report/unload path, not all error branches.
The identity controller is still disarmed; no loader/boot route is enabled.

`runner.py` binds the reviewed hash, one device, existing `su -c`, kernel/config/DT
anchors, a new private remote directory, a single binary transfer, one insertion
and conditional removal to an exclusive local intent/journal. No retry/resume.
It refuses by default unless explicitly invoked for one trial with a serial.
The fixed first intent/output already exist and cannot be reused.
Every error stops further commands; timeout, malformed completion, journal
failure or residual handles forbid automatic reads, cleanup and unload.
The local ADB-client timeout does not cancel an operation in the remote kernel.

Tests use only fake ADB, including completion loss after every step, false
release, unexpected report/state, journal failure and consumed-intent replay.
They do not demonstrate that the remote script, privilege path or allocator
has run successfully on Android. Root-directory identity checks and nonce/frame
binding are not a proof against a malicious concurrent root actor; operation
requires serialized use of the device by the operator.

An exact artifact and reviewed runner do not establish platform lifetime/DMA
safety. The comparison does not start a new trial: another preflight requires
a fresh reviewed intent in the appropriate consent scope. Never delete old
records or weaken guards to make the CLI run. Future changed DTs must stop again.
No claim of 32 MiB capacity, DMA isolation, cache publication or boot readiness.
