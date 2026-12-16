# Fixed Image-size CMA experiment

**One authorized real trial completed; `cma_alloc()` returned NULL.**
No pages acquired, no release call, no residual self-reference. Normal unload,
module absence and removal of owned remote files/directory were confirmed.
No retry, smaller probe, payload or handoff followed.

- Fixed 32,768,000 bytes, 8,000 × 4 KiB pages; base align order 9 (2 MiB).
- Module `q3_cma_imagefit`, separate O=/M= and exact-artifact runner policy.
- CFI, SCS, Full LTO, MODVERSIONS, PAC/BTI and reviewed protections retained.
- Source/core-lifetime, mock C/UBSan, fake-ADB freeze and artifact-negative tests.
- Same transport engine as the small trial in a fresh module instance, with
  fixed separate name/hash/geometry/prefix/scope; no runtime size/hash arguments.
- Only one external `cma_alloc`, and one immediate `cma_release` if acquired.
  Internal CMA attempts/blocking are not bounded by an external hard deadline.
- Release failure keeps core handles/self-pin, blocks normal unload and stops
  all subsequent device calls; no retry/recovery/forced unload.

The consumed CLI guard and evidence directory cannot be reused. Previous small
trials and captures remain intact. `build-verification.json` records offline
checks; `runtime-verification.json` records the later hardware outcome.

The observed NULL does not identify bitmap occupancy versus isolation/migration
failure, quantify usable capacity, prove that another time would succeed, or
invalidate the earlier 2 MiB result. The host layout still requests 32 MiB:
this experiment did not adopt the 31.25 MiB alternative in staging/loader models.

See [result and limitations](../../docs/reports/2026-11-30-cma-imagefit-result.md).
Private evidence: `private-diagnostics/cma-imagefit-build-01/` and
`private-diagnostics/cma-imagefit-live-01/`.
