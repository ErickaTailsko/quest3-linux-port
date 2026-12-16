#!/usr/bin/env python3
"""Synthetic relative geometry and import/provenance negatives; no device access."""
import hashlib
import importlib.util
from pathlib import Path
import random
import subprocess
import tempfile

here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('contig_range_review', here / 'review.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
config = ''.join(f'{k}={v}\n' for k, v in m.REQUIRED.items())
names = ('alloc_contig_range', 'free_contig_range', 'get_pfnblock_flags_mask',
         'pfn_valid', 'mem_section', 'stop_machine')
table = ''.join(f'0x12345678\t{n}\tvmlinux\tEXPORT_SYMBOL_GPL\n' for n in names)


def reject(fn, *args):
    try:
        fn(*args)
    except (ValueError, OSError):
        return
    raise AssertionError('unreviewed input accepted')


r = m.assess(config, table, 28049408)
assert r['status'] == 'PENDING' and r['request_bytes'] == 28 * 1024 * 1024
assert r['isolation_alignment_bytes'] == 4 * 1024 * 1024
a, b = r['image_aligned_offsets']
assert (a['envelope_pages'], a['head_overhang_pages'], a['tail_overhang_pages']) == (7168, 0, 0)
assert (b['envelope_pages'], b['head_overhang_pages'], b['tail_overhang_pages']) == (8192, 512, 512)
assert r['raw_range_pair_exported'] and not r['hotplug_read_pair_exported']
assert not r['zone_scanner_exported']
assert not m.assess(config, '', 28049408)['raw_range_pair_exported']
foreign = table.replace('alloc_contig_range\tvmlinux', 'alloc_contig_range\tother_provider')
assert not m.assess(config, foreign, 28049408)['raw_range_pair_exported']
namespaced = table.replace('alloc_contig_range\tvmlinux\tEXPORT_SYMBOL_GPL\n',
                           'alloc_contig_range\tvmlinux\tEXPORT_SYMBOL_GPL\tUNREVIEWED\n')
assert not m.assess(config, namespaced, 28049408)['raw_range_pair_exported']
complete = ''.join(f'0x12345678\t{n}\tvmlinux\tEXPORT_SYMBOL_GPL\n' for n in m.SYMBOLS)
all_exports = m.assess(config, complete, 28049408)
assert all_exports['hotplug_read_pair_exported'] and all_exports['zone_scanner_exported']
for result in (r, all_exports):
    assert len(result['unresolved']) == 5 and result['status'] == 'PENDING'
    for key in ('target_pfn_selected', 'candidate_selection_implemented',
                'metadata_lifetime_proven', 'migratetype_handoff_proven',
                'ownership_acquired', 'hardware_runner_created', 'retry_authorized',
                'source_binary_equivalence_proven', 'snapshot_is_grant',
                'boot_ready', 'exhaustive_impossibility_proven'):
        assert result[key] is False, key
    assert result['device_commands_issued'] == 0
unset_form = config.replace('CONFIG_HUGETLBFS=n', '# CONFIG_HUGETLBFS is not set')
assert m.assess(unset_form, table, 28049408) == r
for cfg, tab, size in (
        (config, table, True), (config, table, 0), (config, table, -1),
        (config, table, 1 << 33), (config + config, table, 28049408),
        (config + 'garbage\n', table, 28049408),
        (config, table + table, 28049408),
        (config, table.replace('0x12345678', 'bad-crc'), 28049408)):
    reject(m.assess, cfg, tab, size)
for name in m.REQUIRED:
    changed = config.replace(f'{name}={m.REQUIRED[name]}',
                             f'{name}={"n" if m.REQUIRED[name] != "n" else "y"}')
    reject(m.assess, changed, table, 28049408)
for pages, offset in ((True, 0), (0, 0), (-1, 0), (1 << 32, 0),
                      (1, True), (1, -1), (1, 1024)):
    reject(m.envelope, pages, offset)
# Every offset in a synthetic unit; no absolute address/PFN or page metadata.
for offset in range(1024):
    e = m.envelope(7168, offset)
    expected = 7168 if offset == 0 else 8192
    assert e['envelope_pages'] == expected
    assert e['head_overhang_pages'] + 7168 + e['tail_overhang_pages'] == expected
rng = random.Random(14)
for _ in range(2000):
    pages, offset = rng.randrange(1, 32769), rng.randrange(1024)
    e = m.envelope(pages, offset)
    assert e['envelope_pages'] % 1024 == 0
    assert e['head_overhang_pages'] == offset and 0 <= e['tail_overhang_pages'] < 1024
    assert e['envelope_pages'] == offset + pages + e['tail_overhang_pages']
with tempfile.TemporaryDirectory(prefix='acr-review-', dir='/tmp/opencode') as tmp:
    root = Path(tmp)
    # Substitute pins only in the isolated test module, never in production.
    expected = dict(m.SOURCE_PINS)
    for name in expected:
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(('fixture: ' + name).encode())
    reject(m.check_sources, root)
    try:
        m.SOURCE_PINS = {name: hashlib.sha256((root / name).read_bytes()).hexdigest()
                         for name in expected}
        assert m.check_sources(root) == m.SOURCE_PINS
        (root / 'mm/page_isolation.c').write_bytes(b'changed')
        reject(m.check_sources, root)
    finally:
        m.SOURCE_PINS = expected
res = subprocess.run(['python3', str(here / 'review.py')], capture_output=True)
assert res.returncode == 2 and not res.stdout
print('PASS ACR offline review: 4MiB isolation vs 2MiB Image alignment, 1024 offsets, '
      '2000 relative cases; import/profile/provenance negatives; availability never grants ownership')
