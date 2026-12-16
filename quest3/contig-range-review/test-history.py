#!/usr/bin/env python3
"""Compare abstract run bounds to exhaustive short sequences and reject bad archives."""
from itertools import product
import history

for length in range(13):
    by_count = {}
    for bits in product('01', repeat=length):
        by_count.setdefault(bits.count('1'), []).append(max(map(len, ''.join(bits).split('0'))))
    for count, runs in by_count.items():
        assert history.bounds(count, length - count) == (min(runs), max(runs))

zones = ''.join(f'Node 0, zone {z}\n' for z in ('DMA', 'DMA32', 'Normal', 'Movable'))
zones += ' spanned 0\n present 0\n managed 0\n'
types = ('Page block order: 10\nPages per block:  1024\n'
         'Number of blocks type Unmovable Movable Reclaimable CMA HighAtomic Isolate\n'
         'Node 0, zone DMA 1 12 0 0 0 0\nNode 0, zone Normal 1 13 0 0 0 0\n')
r = history.analyze(zones, types)
assert not r['abstract_label_bounds']['DMA']['seven_labels_forced']
assert r['abstract_label_bounds']['Normal']['seven_labels_forced']
assert not r['physical_adjacency_proven'] and not r['current_availability_proven']
for zone, table in ((zones.replace('managed 0', 'managed 1'), types),
                    (zones + ' present 0\n', types), (zones.replace('Node 0', 'Node 1'), types),
                    (zones, types.replace('1024', '512')), (zones, types.replace('13', '-1')),
                    (zones, types.replace('Normal', 'DMA')), (zones, types + types),
                    (zones, types.replace('Movable Reclaimable', 'Reclaimable Movable'))):
    try:
        history.analyze(zone, table)
    except ValueError:
        continue
    raise AssertionError('invalid evidence accepted')
print('PASS 8191 label sequences, threshold and zone/profile negatives; no physical claims')
