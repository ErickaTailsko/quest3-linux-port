#!/usr/bin/env python3
"""Check archived zone totals only. No PFNs, device calls or candidate search."""
import hashlib
import json
from pathlib import Path
import re

ARCHIVES = ('memory-feasibility-01', 'memory-maps-20261117T101933Z')


def bounds(movable, other):
    """Extremes of the longest run in an abstract permutation of block labels."""
    if any(type(n) is not int or n < 0 for n in (movable, other)):
        raise ValueError('invalid block counts')
    # Other labels separate at most other+1 runs; distribute evenly or cluster.
    return (movable + other) // (other + 1), movable


def analyze(zones, types):
    rows = re.split(r'^Node\s+(\d+), zone\s+(\w+)[ \t]*$', zones, flags=re.M)
    if rows[0].strip() or rows[1::3] != ['0'] * 4 or rows[2::3] != [
            'DMA', 'DMA32', 'Normal', 'Movable']:
        raise ValueError('unexpected archived zone profile')
    fields = {}
    for key in ('spanned', 'present', 'managed'):
        values = re.findall(r'^[ \t]*' + key + r'[ \t]+(\d+)[ \t]*$', rows[-1], re.M)
        if len(values) != 1:
            raise ValueError('missing/duplicate Movable zone field')
        fields[key] = int(values[0])
    if any(fields.values()):
        raise ValueError('Movable zone populated; review this profile separately')
    if not types.startswith('Page block order: 10\nPages per block:  1024\n'):
        raise ValueError('unexpected pageblock geometry')
    parts = types.split('Number of blocks type')
    if len(parts) != 2:
        raise ValueError('missing/duplicate block totals')
    header, *records = parts[1].strip().splitlines()
    if header.split() != 'Unmovable Movable Reclaimable CMA HighAtomic Isolate'.split():
        raise ValueError('unexpected block types')
    results = {}
    for line in records:
        row = line.split()
        if (len(row) != 10 or row[:3] != ['Node', '0,', 'zone'] or row[3] in results
                or not all(re.fullmatch('[0-9]+', n) for n in row[4:])):
            raise ValueError('malformed/duplicate totals')
        counts = list(map(int, row[4:]))
        low, high = bounds(counts[1], sum(counts) - counts[1])
        results[row[3]] = dict(minimum_longest_run=low, maximum_longest_run=high,
                               seven_labels_forced=low >= 7, seven_labels_possible=high >= 7)
    if set(results) != {'DMA', 'Normal'}:
        raise ValueError('unexpected populated zones')
    return dict(movable_zone_empty=True, abstract_label_bounds=results,
                physical_adjacency_proven=False, current_availability_proven=False)


def archived(folder):
    manifest = json.loads((folder / 'manifest.json').read_text())
    if (manifest['status'] not in ('captured', 'captured-and-validated') or
            manifest.get('validation', manifest)['same_boot'] is not True):
        raise ValueError('unverified capture')
    data = {}
    for name in ('boot-before.txt', 'boot-after.txt', 'page-size.txt',
                 'zoneinfo.txt', 'pagetypeinfo.txt'):
        blob = (folder / name).read_bytes()
        record = manifest['records'][name]
        if (record['returncode'] != 0 or record['bytes'] != len(blob) or
                record['sha256'] != hashlib.sha256(blob).hexdigest() or
                (folder / (name + '.stderr')).read_bytes()):
            raise ValueError('archive mismatch: ' + name)
        data[name] = blob.decode('ascii')
    if (not data['boot-before.txt'].strip() or data['boot-before.txt'] != data['boot-after.txt']
            or data['page-size.txt'] != '4096\n'):
        raise ValueError('checkpoint or page size mismatch')
    return analyze(data['zoneinfo.txt'], data['pagetypeinfo.txt'])


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[2] / 'private-diagnostics'
    print(json.dumps([archived(root / name) for name in ARCHIVES], indent=2))
