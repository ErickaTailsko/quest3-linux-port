"""Offline DT06 reference audit. Never emit paths, addresses, IDs or specifiers."""
import json
import struct

import trim5_inventory


def cells(raw):
    if not raw or len(raw) % 4:
        raise ValueError('invalid cell array')
    return struct.unpack(f'>{len(raw)//4}I', raw)


def available(tree, path):
    while path:
        if tree[path].get('status', b'okay\0') not in (b'ok\0', b'okay\0'):
            return False
        if path == '/':
            return True
        path = path.rsplit('/', 1)[0] or '/'
    raise ValueError('invalid path')


def handle_index(tree):
    handles = {}
    for path, props in tree.items():
        ids = {props[k] for k in ('phandle', 'linux,phandle') if k in props}
        if not ids:
            continue
        if len(ids) != 1:
            raise ValueError('conflicting handles')
        handle, = cells(ids.pop())
        if handle in (0, 0xffffffff) or handle in handles:
            raise ValueError('invalid or duplicate handle')
        handles[handle] = path
    return handles


def resolve(tree):
    handles = handle_index(tree)
    edges = {}
    for key, width in [('iommus', '#iommu-cells'), ('dmas', '#dma-cells'),
                       ('memory-region', None), ('iommu-map', None)]:
        links = []
        for source, props in sorted(tree.items()):
            if key not in props:
                continue
            words = cells(props[key])
            pos = 0
            while pos < len(words):
                mapped = key == 'iommu-map'
                if mapped and (len(words) % 4 or not words[pos + 3]):
                    raise ValueError('invalid iommu-map tuple')
                target = handles.get(words[pos + int(mapped)])
                if target is None:
                    raise ValueError('unresolved reference')
                count = 4 if mapped else 1
                if width:
                    args, = cells(tree[target].get(width))
                    count += args
                if mapped:
                    _, = cells(tree[target].get('#iommu-cells'))
                if key == 'memory-region' and target.rsplit('/', 1)[0] != '/reserved-memory':
                    raise ValueError('memory target outside reserved-memory')
                if pos + count > len(words):
                    raise ValueError('truncated specifier')
                links.append((source, target, words[pos:pos+count],
                              available(tree, source), available(tree, target)))
                pos += count
        edges[key] = links
    return edges


def compare(before, after):
    trim5_inventory.review(before, after)
    edges = resolve(before)
    if edges != resolve(after):
        raise ValueError('changed dependency graph')
    reserved = {k: v for k, v in before.items() if k.startswith('/reserved-memory/')}
    if any(after[k] != v for k, v in reserved.items()):
        raise ValueError('changed memory reservation')
    default, = [k for k, v in reserved.items() if 'linux,cma-default' in v]
    pool = reserved[default]
    size = int.from_bytes(pool['size'], 'big')
    if (not available(before, default) or 'reusable' not in pool or 'no-map' in pool
            or b'shared-dma-pool' not in pool['compatible'].split(b'\0') or size != 32 << 20):
        raise ValueError('unexpected default pool')
    summary = {}
    for key, links in edges.items():
        summary[key] = dict(references=len(links), providers=len({x[1] for x in links}),
                            enabled_endpoints=sum(a and b for _, _, _, a, b in links))
    targets = [t for _, t, *_ in edges['memory-region']]
    consumers = [s for s, t, *_ in edges['memory-region'] if t == default]
    if (len(consumers) != 1 or before[consumers[0]].get('compatible') != after[consumers[0]].get('compatible')
            or b'qcom,iommu-dma' not in before[consumers[0]].get('compatible', b'').split(b'\0')):
        raise ValueError('unexpected direct default consumer')
    return dict(summary=summary, default_mib=size >> 20, direct_default_refs=targets.count(default),
                reusable_refs=sum('reusable' in reserved[t] for t in targets),
                no_map_refs=sum('no-map' in reserved[t] for t in targets),
                runtime_activity_verified=False, dma_exclusion_proven=False,
                free_default_bytes=None)


if __name__ == '__main__':
    print(json.dumps(compare(*trim5_inventory.archived_trees()), indent=2))
