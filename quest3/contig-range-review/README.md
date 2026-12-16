# Contiguous-range interface and envelope review

**Offline only. No allocator implementation, PFN selection, module or ADB.**

After buddy intent02 acquired seven nonadjacent blocks and released them, this
review narrows what a different `alloc_contig_range` strategy would still need.

- ACR/free are exported; the stock hotplug read-lock pair and zone scanner are
  not. An exported metadata getter is not a lifetime lock.
- Stock isolation alignment is 4 MiB. A 28 MiB request at a relative 2 MiB
  offset occupies a **32 MiB isolation envelope**, not merely 28 MiB.
  A 4 MiB-aligned request removes that overhang but does not establish ownership.
- A snapshot of MOVABLE metadata does not prove that its migration type stays
  unchanged until isolation/undo. The supplied type is used for restoration.
- Notifiers, a module-private mutex, holding the zone spinlock across ACR, or
  running a sleeping allocator inside stop_machine are **not approved solutions**.
- Zero ACR return is the grant; release must match its exact original range,
  never arbitrary apparently free memory. There is no operational path here.

`review.py` checks the reviewed source hashes, a restricted stock config profile,
export availability and **relative synthetic** envelope geometry. It always
reports PENDING: even a fixture with every interface exported does not supply
selection, synchronization or ownership evidence. It does not inspect live RAM,
choose a candidate, accept a device PFN, or authorize a trial.

`test-review.py` covers all 1,024 offsets in a synthetic 4 MiB unit, randomized
relative geometry, bad config/exports/provenance and false ownership claims.
These tests are not tests of the Linux allocator or its concurrency.

See [source review and next gates](../../docs/reports/2026-12-14-contig-range-admission-review.md).
