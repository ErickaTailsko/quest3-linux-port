"""Cross-check all CWG pairs, interval endpoints and a misaligned counterexample."""
from itertools import product
from trim5_cache_bounds import cwg_bound, review, retention


def reject(fn, arg):
    try:
        fn(arg)
    except ValueError:
        return
    raise AssertionError('unexpected acceptance')


for a, b in product(range(16), repeat=2):
    if max(a, b) > 9:
        reject(cwg_bound, (a, b))
    else:
        assert cwg_bound((a, b)) == max(4 * 2**(v or 9) for v in (a, b))
for bad in ((), (False,), (4.0,), (-1,), (4,) * 33, [4]):
    reject(cwg_bound, bad)

result = review(retention())
assert result['overall'] == 'PENDING' and not result['cache_publication_proven']
assert result['aligned_line_hypotheses'] == (64, 128, 256, 512, 1024, 2048)
for row, pages in zip(result['spans'].values(), (5920, 146, 171)):
    end = pages * 4096
    assert row['steps'] * 64 == end == row['bytes']
    assert row['missed_by_file_only'] > 0
    for line in result['aligned_line_hypotheses']:
        last = (end - 64) // line * line
        assert last + line == end
        # A size bound alone allows this shifted interval to cross the end.
        if line > 64:
            assert last + 1 <= end - 64 < end < last + 1 + line
for key in ('line_after', 'rechecked', 'zeros', 'held', 'cache_publication_proven'):
    record = retention()
    record['report'][key] = 1
    reject(review, record)
print('PASS trim5 conditional spans and CWG pairs; publication pending')
