#!/usr/bin/env python3
"""Route-gate regression: availability must never imply a physical grant."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location('allocator_routes',
                                             Path(__file__).with_name('review.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
config = 'CONFIG_ARM64_4K_PAGES=y\nCONFIG_FORCE_MAX_ZONEORDER=11\n'
table = ''.join('0x00000000\t%s\tvmlinux\tEXPORT_SYMBOL_GPL\n' % s
                for s in m.SYMBOLS if s != 'alloc_contig_pages')
r = m.assess(config, table, 28049408)
assert r['request_bytes'] == 28 * m.MIB and r['request_pages'] == 7168
assert r['required_buddy_order'] == 13 and r['max_buddy_allocation_bytes'] == 4 * m.MIB
assert not r['buddy_fits'] and not r['alloc_pages_exact_fits']
assert not r['zone_scanning_allocator_exported'] and r['raw_range_pair_exported']
assert r['cma_pair_exported']
for key in ('raw_range_allocator_selects_destination',
            'raw_range_candidate_selection_reviewed',
            'dma_api_is_independent_large_physical_allocator',
            'vmalloc_proves_physical_contiguity', 'nonexported_function_lookup_allowed',
            'dedicated_cma_borrowing_allowed', 'cma_retry_authorized',
            'available_memory_measured', 'grant_observed',
            'allocator_validated_on_target', 'boot_ready',
            'exhaustive_impossibility_proven'):
    assert r[key] is False, key
assert m.assess(config, table, 4 * m.MIB)['buddy_fits']
assert not m.assess(config, table, 4 * m.MIB + 1)['buddy_fits']
missing = m.assess(config, '', 28049408)
assert not missing['cma_pair_exported'] and not missing['raw_range_pair_exported']
new_export = m.assess(config, table +
                     '0x00000000\talloc_contig_pages\tvmlinux\tEXPORT_SYMBOL\n', 28049408)
assert new_export['zone_scanning_allocator_exported']
assert not new_export['grant_observed'] and not new_export['allocator_validated_on_target']
for cfg, tab, size in (
        (config, table, 0), (config, table, -1), (config, table, True),
        (config, table, 1 << 33),
        (config.replace('=11', '=14'), table, 28049408),
        (config.replace('4K', '64K'), table, 28049408),
        (config + config, table, 28049408),
        (config, table + table, 28049408),
        (config, 'not-a-crc cma_alloc vmlinux EXPORT_SYMBOL', 28049408)):
    try:
        m.assess(cfg, tab, size)
    except ValueError:
        pass
    else:
        raise AssertionError('unsupported evidence accepted')
print('PASS allocator routes: 28 MiB/order13 rejected by buddy MAX_ORDER11; '
      'unexported scanner, range-vs-grant, DMA/VA distinction, missing exports '
      'and no ownership/boot claims')
