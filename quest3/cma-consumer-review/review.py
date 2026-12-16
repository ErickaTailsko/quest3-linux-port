#!/usr/bin/env python3
"""Offline DT/config consumer wiring; never observes ownership or uses ADB."""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import struct

REPO = Path(__file__).resolve().parents[2]
DEFAULT = '/reserved-memory/linux,cma'


def enabled(nodes, path):
    parts = path.strip('/').split('/')
    paths = ['/'] + ['/' + '/'.join(parts[:i]) for i in range(1, len(parts) + 1)]
    return all(nodes.get(p, {}).get('status') in (None, b'okay\0', b'ok\0') for p in paths)


def label(path):
    # No unit addresses, physical ranges, phandle values or capabilities exported.
    return '/'.join(part.split('@', 1)[0] for part in path.split('/'))


def analyze(nodes, config):
    if DEFAULT not in nodes:
        raise ValueError('default CMA node absent')
    settings = dict(re.findall(r'^(CONFIG_\w+)=(.+)$', config, re.M))
    phandles = {}
    for path, props in nodes.items():
        values = [props[k] for k in ('phandle', 'linux,phandle') if k in props]
        if not values:
            continue
        if any(len(v) != 4 for v in values) or len(set(values)) != 1:
            raise ValueError('malformed/conflicting phandle')
        value = struct.unpack('>I', values[0])[0]
        if value in (0, 0xffffffff) or value in phandles:
            raise ValueError('invalid/duplicate phandle')
        phandles[value] = path

    def regions(props):
        data = props.get('memory-region', b'')
        if len(data) % 4:
            raise ValueError('malformed memory-region')
        result = []
        for (value,) in struct.iter_unpack('>I', data):
            if value not in phandles:
                raise ValueError('unresolved memory-region')
            result.append(phandles[value])
        return result

    direct, heaps = [], []
    for path, props in nodes.items():
        refs = regions(props)
        if DEFAULT in refs:
            direct.append(dict(node=label(path), available_in_dt=enabled(nodes, path),
                               compatible=[v.decode('ascii') for v in
                                           props.get('compatible', b'').split(b'\0') if v]))
        parent = path.rsplit('/', 1)[0] or '/'
        if b'qcom,dma-heaps' not in nodes.get(parent, {}).get('compatible', b'').split(b'\0'):
            continue
        if 'qcom,dma-heap-name' not in props:
            raise ValueError('heap missing mandatory name')
        raw_name = props['qcom,dma-heap-name']
        if not raw_name.endswith(b'\0') or b'\0' in raw_name[:-1]:
            raise ValueError('malformed heap name')
        raw_type = props.get('qcom,dma-heap-type', b'')
        if len(raw_type) != 4:
            raise ValueError('heap missing/malformed type')
        kind = struct.unpack('>I', raw_type)[0]
        if kind == 2 and len(refs) > 1:
            raise ValueError('multi-region CMA heap outside reviewed index-0 profile')
        heaps.append(dict(name=raw_name[:-1].decode('ascii'), type=kind,
                          available_in_dt=enabled(nodes, path),
                          memory_regions=[label(p) for p in refs],
                          default_cma_reference=DEFAULT in refs,
                          source_binding=('explicit-device-cma' if refs else
                                          'no-memory-region-no-implicit-fallback') if kind == 2
                                         else 'not-cma-heap'))
    qcom_enabled = (settings.get('CONFIG_QCOM_DMABUF_HEAPS') in ('y', 'm') and
                    settings.get('CONFIG_QCOM_DMABUF_HEAPS_CMA') == 'y')
    return dict(
        scope='offline DT wiring and captured config, not live allocation ownership',
        default_cma_direct_dt_consumers=direct, qcom_dt_heaps=heaps,
        qcom_cma_heaps_configured=qcom_enabled,
        qcom_cma_heap_count=sum(h['type'] == 2 and h['available_in_dt'] for h in heaps),
        qcom_cma_heaps_linked_to_default=sum(h['type'] == 2 and h['available_in_dt']
                                          and h['default_cma_reference'] for h in heaps),
        generic_dmabuf_cma_heap_enabled=settings.get('CONFIG_DMABUF_HEAPS_CMA') in ('y', 'm'),
        ion_enabled=settings.get('CONFIG_ION') in ('y', 'm'),
        coherent_pool_enabled=settings.get('CONFIG_DMA_COHERENT_POOL') == 'y',
        qcom_iommu_backend_configured=settings.get('CONFIG_QCOM_IOMMU_UTIL') in ('y', 'm'),
        minidump_panic_dump_enabled=settings.get('CONFIG_QCOM_MINIDUMP_PANIC_DUMP') == 'y',
        minidump_pstore_only=settings.get('CONFIG_MINIDUMP_PSTORE_ONLY') == 'y',
        dmabuf_sysfs_stats_configured=settings.get('CONFIG_DMABUF_SYSFS_STATS') == 'y',
        current_driver_binding_confirmed=False, current_reservations_identified=False,
        reservation_sizes_measured=False, free_window_measured=False,
        dedicated_pools_may_be_borrowed=False, allocation_authorized=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dtb', type=Path, required=True)
    parser.add_argument('--config', type=Path, required=True)
    args = parser.parse_args()
    spec = importlib.util.spec_from_file_location('consumer_dt_reader',
                                                 REPO / 'quest3/layout-review/fdtcheck.py')
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    nodes, _, _ = reader.read(args.dtb.read_bytes())
    print(json.dumps(analyze(nodes, args.config.read_text()), indent=2))
