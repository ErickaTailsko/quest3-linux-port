#!/usr/bin/env python3
"""Synthetic aligned-window arithmetic, not a measurement of live CMA state."""
POOL_PAGES = 8192
COUNT = 8000
ALIGN_PAGES = 512
PAGE_BYTES = 4096


def candidates(count):
    return tuple(range(0, POOL_PAGES - count + 1, ALIGN_PAGES))


assert COUNT * PAGE_BYTES == 32768000
assert candidates(COUNT) == (0,)
assert len(candidates(512)) == 16
assert POOL_PAGES - COUNT == 192
assert 192 * PAGE_BYTES == 786432
assert candidates(8192) == (0,)
assert candidates(7680) == (0, 512)
# Under order_per_bit=0 and a suitably aligned pool base, even one allocated
# page in the only possible request window prevents a bitmap candidate.
# A page in the untouched tail alone would not obstruct that bitmap window.
for busy in (0, 1, 511, 512, 4096, 7999):
    assert not any(not (start <= busy < start + COUNT) for start in candidates(COUNT))
for busy in (8000, 8191):
    assert any(not (start <= busy < start + COUNT) for start in candidates(COUNT))
# Bitmap-free is necessary but not sufficient: migration/isolation can fail.
# This model deliberately makes no alloc_contig_range-success prediction.
print('PASS imagefit synthetic geometry: one aligned 8000-page candidate in 8192 pages; tail slack is not placement flexibility or live capacity')
