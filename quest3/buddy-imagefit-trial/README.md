# One-shot adjacent-buddy trial

**Protected module reviewed offline; one bounded hardware intent completed.**
This is an allocation-fit experiment, not a BusyBox boot or payload staging path.

`trial.c` calls the reviewed sibling core once from module init:
at most seven order-10/4 MiB grants, no retry or size escalation. It checks
whether their physical union is contiguous, then immediately releases its
own grants using each original handle/order. Gaps and partial allocation
failures reject the transaction and unwind only owned blocks.

Core sources remain in `../buddy-imagefit/`. Build preparation copies those
two source files plus this directory's `trial.c`/`Makefile` into a **new M=**
directory, with a separately copied stock O= preparation. Do not build into
the public source directories or overwrite previous CMA/core candidates.

The module has only `run_once` and an attempt token. It exposes one immutable
read-only report, no physical addresses, writable controls, recovery endpoint,
payload access, driver shutdown, tracing or handoff. Reports are unavailable
until fully formatted. Reader and exit never allocate or retry release.
Uncertain ownership keeps core storage/self-reference and blocks normal unload.

The runner uses an isolated instance of the existing foreground transport.
It requires exact module bytes/SHA, release, config.gz and raw DT SHA; no hash
argument or normalization. It consumes a fixed exclusive authorization guard,
allows one insertion and at most one removal, verifies report/refcount before
normal unload, and cleans only its own confirmed temporary file/directory.
Any error, timeout, malformed/missing completion, residual handle or journal
failure stops all subsequent device commands, including reads and cleanup.

Tests cover actual C bodies with host doubles/UBSan, report/lifetime errors,
fake ADB at every step, old-DT rejection, consumed guards, durable-capture loss
and synthetic ELF/CRC/protection mutations. Those host tests do not themselves
perform target allocation; the subsequent hardware result is recorded below.

`build-verification.json` describes the exact `.ko`. Its
`deployment_enabled=false` means that the verifier does not grant permission
to run hardware; the executable CLI still requires a separate explicit consent
flag and selected serial. Do not run it merely to “check connectivity”.

Each hardware intent requires explicit consent to **one** bounded transaction on the Quest
(root transfer/insertion, up to seven allocations, immediate own-block release,
then guarded normal unload/cleanup only after known safe completion).
Reclaim/compaction and latency are not hard-bounded; timeout does not cancel
remote work. Refusal is a valid result and does not authorize retry.

See [build, tests and exact proposed hardware scope](../../docs/reports/2026-12-08-buddy-imagefit-trial-preparation.md).

The first authorized hardware intent then stopped during preflight: release
and config matched, but raw DT hash differed in a new boot. Six completions
were known; no upload, module insertion or allocation occurred. Guard 01 is
consumed and no commands followed the stop. A new DT capture/comparison needs
its own scope; do not replay the CLI to bypass the stop.
See [preflight result](../../docs/reports/2026-12-08-buddy-imagefit-preflight-dtb-mismatch.md).

Two subsequent read-only DT captures stopped with incomplete data/no completion
frame; capture03 was a separately user-requested restart after capture02.
Capture04 then completed through a fresh bounded 16 KiB chunk collector;
the prior incomplete captures remain inconclusive. The complete DT differs only
in an RPC capability `reg` and matching unit address after offline comparison.
Intent02 has a **separate** wrapper (`runner-02.py`) and exact raw-DT pin; the
original runner, consumed guard, artifact, and transaction policy are untouched.
The 103-group host suite passed before intent02 execution.
See [transfer interruption and recovery boundary](../../docs/reports/2026-12-08-dtb-transfer-interrupted.md).
See [capture04 and intent02 review](../../docs/reports/2026-12-08-buddy-intent02-dtb-review.md).

Intent02 subsequently completed on hardware: seven order-10 grants were made
but were **not adjacent**. The core released its owned blocks; the runner saw
zero retained blocks/no self-reference, then confirmed normal unload and owned
temporary cleanup. Guard02 is consumed. `released=0` is the wrapper's
success-fit release flag, not residual ownership on this refused path. No
allocation-fit retry, payload or handoff is authorized by this result.
See [intent02 device result](../../docs/reports/2026-12-08-buddy-intent02-result.md).
