# Bounded chunked DT collector — offline tested, not used on the Quest

Read-only alternative to the two interrupted large transfers. No module,
allocator trial, remote file write, driver shutdown or reset.

- One selected ready device; fresh exclusive out/guard, no resume or retry.
- At most 64 requests, each collecting 16 KiB through four 4 KiB dd records
  plus base64. Stock kernfs caps each binary read to PAGE_SIZE; using
  `bs=16384 count=1` would incorrectly accept a short record.
- First chunk supplies a checked FDT header/total; total must be **below 1 MiB**.
  Each chunk length must match its exact offset/remaining bytes.
- Strict base64, parser validation, final full-file SHA-256 equality, boot
  guard on every command and equal before/after checkpoints.
- Wire output capped per request and in aggregate. dd stderr is discarded,
  so success is **not inferred from the last pipeline command**: lengths,
  whole-file hash and FDT parsing must all pass.
- Raw transport status/length/hash recorded before frame parsing. Any error,
  partial output, unknown frame, timeout or journal failure stops all calls.
- Partial chunks never become `live.dtb`; old attempts are not combined.

`test-collector.py` uses fake transport only, including partial chunks, status
255, missing frames, remote guard failure, wrong hash/boot, consumed guards,
durable-capture loss and timeout at every step. It does not validate connection
stability or Android utility availability in hardware.

This collector does not clear the freeze of a prior inconclusive operation.
A separately scoped restart/recovery is needed before another device command.
It never changes a module's raw-DT admission hash.
