# Stock allocator route review

Offline checks only. This is **not a new allocator** or a target allocation
test. It validates the limits of reviewed alternatives for the trim4 Image.

- 28 MiB requires buddy order 13; stock MAX_ORDER=11 permits at most order 10.
- alloc_pages_exact starts with a buddy allocation; it does not bypass this.
- alloc_contig_pages searches zones but is not exported in the stock table.
- alloc_contig_range is exported but takes a caller-selected PFN range. A safe
  destination-selection policy is not implemented or approved here.
- DMA-direct falls back through CMA/buddy; IOVA/VA continuity is not a proof
  of physical continuity. No device DMA identity or mapping is invented.

No kallsyms/kprobe resolution of nonexported functions, copied private allocator
internals, private pool borrowing, manual PFN writes or CMA retry is permitted
by this review. Export availability is not proof of free space or ownership.

The exported CMA pair remains a real allocator, but the last instrumented
Image-sized request was refused. No Image destination is currently retained.

Buddy intent02 subsequently obtained seven grants but no adjacent union, and
released them. A separate [ACR admission review](../contig-range-review/README.md)
now records the 4 MiB isolation envelope and unresolved metadata/migratetype
handoff. It does not implement or authorize another allocation.
