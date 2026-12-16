#!/usr/bin/env python3
"""Offline ACR interface/envelope review; never selects a device PFN or allocates."""
import argparse
import hashlib
import json
from pathlib import Path
import re

PAGE = 4096
ALIGN_PAGES = 1024
SYMBOLS = (
    'alloc_contig_range', 'free_contig_range', 'alloc_contig_pages',
    'get_online_mems', 'put_online_mems', 'mem_hotplug_lock',
    'get_pfnblock_flags_mask', 'pfn_valid', 'page_is_ram', 'contig_page_data',
    'mem_section', 'register_memory_notifier', 'unregister_memory_notifier',
    '__percpu_down_read', 'stop_machine',
)
REQUIRED = {
    'CONFIG_ARM64_4K_PAGES': 'y', 'CONFIG_FORCE_MAX_ZONEORDER': '11',
    'CONFIG_MEMORY_HOTPLUG': 'y', 'CONFIG_MEMORY_HOTREMOVE': 'y',
    'CONFIG_CONTIG_ALLOC': 'y', 'CONFIG_COMPACTION': 'y',
    'CONFIG_HUGETLB_PAGE': 'n', 'CONFIG_HUGETLBFS': 'n',
    'CONFIG_CFI_CLANG': 'y', 'CONFIG_CFI_PERMISSIVE': 'n',
    'CONFIG_SHADOW_CALL_STACK': 'y', 'CONFIG_LTO_CLANG_FULL': 'y',
    'CONFIG_MODVERSIONS': 'y', 'CONFIG_ARM64_PTR_AUTH': 'y',
    'CONFIG_ARM64_BTI_KERNEL': 'y', 'CONFIG_STACKPROTECTOR_STRONG': 'y',
}
SOURCE_PINS = {
    'mm/page_alloc.c': 'e38e646cdbfd718a88465f979cdb925eea97e25e7ad233acb490bc53b6008921',
    'mm/page_isolation.c': '8435ec2753a357c04aff1bef95e058a500925de23aecdfb2d367e780f43e256e',
    'mm/memory_hotplug.c': '2fa1654bcc690c5d338366337bffaf5fc1da6e74a418497009760a0bfcf63c95',
    'include/linux/memory_hotplug.h': 'c214776a79d0e61ea213213166eda5905d13b67ae16ca7d4f0e735ec930be16d',
    'include/linux/pageblock-flags.h': '4470a711cd3d320155ea83b639b18777a62e457e8ed7bf6fdf254adf0e4f42c3',
    'include/linux/gfp.h': '7200cb462553ac918344bd20196e741a1a4bfd93cd5d7861f73616b26416c236',
}


def check_sources(root):
    """Bind the textual review to its files, not to a claim of binary equivalence."""
    for relative, expected in SOURCE_PINS.items():
        if hashlib.sha256((root / relative).read_bytes()).hexdigest() != expected:
            raise ValueError('reviewed source changed: ' + relative)
    return dict(SOURCE_PINS)


def envelope(pages, relative_offset):
    """Offsets are within ONE synthetic alignment unit, never device PFNs."""
    if (type(pages) is not int or not 0 < pages <= (1 << 32) // PAGE or
            type(relative_offset) is not int or not 0 <= relative_offset < ALIGN_PAGES):
        raise ValueError('unsupported relative geometry')
    outer_pages = ((relative_offset + pages + ALIGN_PAGES - 1) // ALIGN_PAGES) * ALIGN_PAGES
    return dict(request_pages=pages, relative_offset_pages=relative_offset,
                envelope_pages=outer_pages, head_overhang_pages=relative_offset,
                tail_overhang_pages=outer_pages - relative_offset - pages)


def assess(config, symvers, image_size):
    if type(image_size) is not int or not 0 < image_size <= 1 << 32:
        raise ValueError('invalid Image size')
    settings = {}
    for line in config.splitlines():
        match = re.fullmatch(r'(CONFIG_\w+)=(.+)', line)
        unset = re.fullmatch(r'# (CONFIG_\w+) is not set', line)
        if match or unset:
            key, value = match.groups() if match else (unset[1], 'n')
            if key in settings:
                raise ValueError('duplicate setting: ' + key)
            settings[key] = value
        elif line.strip() and not line.startswith('#'):
            raise ValueError('malformed config line')
    for key, expected in REQUIRED.items():
        if settings.get(key, 'n') != expected:
            raise ValueError('unsupported reviewed profile: ' + key)
    exports = {}
    for line in symvers.splitlines():
        fields = line.split()
        if len(fields) >= 2 and fields[1] in SYMBOLS:
            if (len(fields) not in (4, 5) or fields[1] in exports or
                    not re.fullmatch(r'0x[0-9a-fA-F]{8}', fields[0]) or
                    fields[3] not in ('EXPORT_SYMBOL', 'EXPORT_SYMBOL_GPL')):
                raise ValueError('malformed/duplicate relevant export')
            exports[fields[1]] = dict(crc=fields[0], provider=fields[2],
                                      kind=fields[3], namespace=fields[4] if len(fields) == 5 else '')

    def usable(name):
        item = exports.get(name)
        return bool(item and item['provider'] == 'vmlinux' and not item['namespace'])

    request = ((image_size + 2 * 1024 * 1024 - 1) // (2 * 1024 * 1024)) * (2 * 1024 * 1024)
    pages = request // PAGE
    return dict(
        scope='offline interfaces and relative envelope only; no candidate selection',
        status='PENDING', image_size_bytes=image_size, request_bytes=request,
        isolation_alignment_bytes=PAGE * ALIGN_PAGES, pageblock_order=10,
        image_aligned_offsets=[envelope(pages, x) for x in (0, ALIGN_PAGES // 2)],
        relevant_exports=exports,
        raw_range_pair_exported=all(usable(n) for n in ('alloc_contig_range', 'free_contig_range')),
        hotplug_read_pair_exported=all(usable(n) for n in ('get_online_mems', 'put_online_mems')),
        zone_scanner_exported=usable('alloc_contig_pages'),
        unresolved=[
            'metadata lifetime throughout selection, allocation and release',
            'atomic admission of original migratetype through isolation/undo',
            'online single-zone full envelope, holes/reservations/CMA exclusion',
            'bounded candidate selection, no retry and no transient-impact deadline claim',
            'one-shot ownership/report/release lifecycle for the vendor ABI',
        ],
        target_pfn_selected=False, candidate_selection_implemented=False,
        source_binary_equivalence_proven=False, snapshot_is_grant=False,
        metadata_lifetime_proven=False, migratetype_handoff_proven=False,
        ownership_acquired=False, hardware_runner_created=False,
        retry_authorized=False, device_commands_issued=0, boot_ready=False,
        exhaustive_impossibility_proven=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('config', 'symvers', 'source-root'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--image-size', type=int, required=True)
    args = parser.parse_args()
    try:
        pins = check_sources(args.source_root)
        result = assess(args.config.read_text(), args.symvers.read_text(), args.image_size)
        result['reviewed_source_sha256'] = pins
        print(json.dumps(result, indent=2))
    except (OSError, ValueError) as error:
        parser.exit(2, str(error) + '\n')
