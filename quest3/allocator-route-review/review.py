#!/usr/bin/env python3
"""Offline stock allocator-route checks; no memory allocation or device access."""
import argparse
import json
from pathlib import Path
import re

MIB = 1024 * 1024
SYMBOLS = (
    'cma_alloc', 'cma_release', '__alloc_pages_nodemask', 'alloc_pages_exact',
    'free_pages_exact', 'alloc_contig_pages', 'alloc_contig_range',
    'free_contig_range', 'dma_alloc_pages', 'dma_free_pages', 'dma_alloc_attrs',
)


def assess(config, symvers, image_size):
    if type(image_size) is not int or image_size <= 0 or image_size > 1 << 32:
        raise ValueError('invalid Image footprint')
    settings = {}
    for key, value in re.findall(r'^(CONFIG_\w+)=(.+)$', config, re.M):
        if key in settings:
            raise ValueError('duplicate config setting')
        settings[key] = value
    if settings.get('CONFIG_ARM64_4K_PAGES') != 'y':
        raise ValueError('only reviewed 4 KiB profile supported')
    if settings.get('CONFIG_FORCE_MAX_ZONEORDER') != '11':
        raise ValueError('only reviewed MAX_ORDER=11 profile supported')
    exports = {}
    for line in symvers.splitlines():
        fields = line.split()
        if len(fields) >= 2 and fields[1] in SYMBOLS:
            if (len(fields) not in (4, 5) or
                    not re.fullmatch(r'0x[0-9a-fA-F]{8}', fields[0]) or
                    fields[3] not in ('EXPORT_SYMBOL', 'EXPORT_SYMBOL_GPL') or
                    fields[1] in exports):
                raise ValueError('malformed/duplicate relevant export')
            exports[fields[1]] = dict(crc=fields[0], provider=fields[2],
                                      kind=fields[3],
                                      namespace=fields[4] if len(fields) == 5 else '')
    request = ((image_size + 2 * MIB - 1) // (2 * MIB)) * (2 * MIB)
    pages = request // 4096
    order = (pages - 1).bit_length()
    max_buddy = 4096 << 10
    return dict(
        scope='offline route availability/size constraints, not allocator validation on target',
        image_size_bytes=image_size, request_bytes=request, request_pages=pages,
        required_buddy_order=order, max_order_exclusive=11,
        max_buddy_allocation_bytes=max_buddy,
        relevant_exports=exports,
        buddy_fits=request <= max_buddy,
        alloc_pages_exact_fits=request <= max_buddy,
        zone_scanning_allocator_exported='alloc_contig_pages' in exports,
        cma_pair_exported=all(s in exports for s in ('cma_alloc', 'cma_release')),
        raw_range_pair_exported=all(s in exports for s in
                                   ('alloc_contig_range', 'free_contig_range')),
        raw_range_allocator_selects_destination=False,
        raw_range_candidate_selection_reviewed=False,
        dma_api_is_independent_large_physical_allocator=False,
        vmalloc_proves_physical_contiguity=False,
        nonexported_function_lookup_allowed=False,
        dedicated_cma_borrowing_allowed=False,
        cma_retry_authorized=False,
        available_memory_measured=False,
        grant_observed=False,
        allocator_validated_on_target=False,
        boot_ready=False,
        exhaustive_impossibility_proven=False)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--symvers', type=Path, required=True)
    p.add_argument('--image-size', type=int, required=True)
    args = p.parse_args()
    print(json.dumps(assess(args.config.read_text(), args.symvers.read_text(),
                           args.image_size), indent=2))
