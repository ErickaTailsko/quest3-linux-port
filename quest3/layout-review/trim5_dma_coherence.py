"""Offline model of the trim5 OF coherence lookup, not runtime DMA state."""
import json

import trim5_dependencies as deps
from trim5_peripherals import BUILD, USB, checked


def origin(tree, node):
    # __of_get_dma_parent can redirect through a named interconnect.
    # Only the ordinary parent chain was reviewed for DT06.
    while True:
        props = tree[node]
        if 'dma-coherent' in props:
            if props['dma-coherent'] != b'':
                raise ValueError('malformed coherence flag')
            return node
        if b'dma-mem' in props.get('interconnect-names', b'').split(b'\0'):
            raise ValueError('unreviewed DMA parent')
        if node == '/':
            return None
        node = node.rsplit('/', 1)[0] or '/'


def usb_device(tree, glue):
    core, = [path for path, props in tree.items()
             if path.rsplit('/', 1)[0] == glue and deps.available(tree, path)
             and b'snps,dwc3' in props.get('compatible', b'').split(b'\0')]
    return core, glue if 'linux,sysdev_is_parent' in tree[core] else core


def classify(nodes, origins):
    return dict(direct=sum(origins[n] == n for n in nodes),
                inherited=sum(origins[n] not in (None, n) for n in nodes),
                absent=sum(origins[n] is None for n in nodes))


def audit():
    config = checked(BUILD / '.config',
                     '837d3180318f588ee6abb08dee4685ccc3c00d06403a44dbdbd4071f6121ecf0')
    required = {'ARCH_HAS_SETUP_DMA_OPS', 'ARCH_HAS_SYNC_DMA_FOR_DEVICE', 'ARCH_HAS_SYNC_DMA_FOR_CPU',
                'ARCH_HAS_DMA_PREP_COHERENT', 'IOMMU_DMA', 'USB_DWC3', 'USB_DWC3_MSM'}
    if (b'CONFIG_OF_DMA_DEFAULT_COHERENT=y' in config or
            not all(f'CONFIG_{key}=y'.encode() in config.splitlines() for key in required)):
        raise ValueError('unreviewed DMA configuration')
    before, after = deps.trim5_inventory.archived_trees()
    deps.compare(before, after)
    origins = {n: origin(before, n) for n in before}
    if origins != {n: origin(after, n) for n in after}:
        raise ValueError('changed DMA coherence ancestry')
    core, device = usb_device(before, USB)
    if ((core, device) != usb_device(after, USB) or core != device or origins[device] != device
            or origins[USB] is not None):
        raise ValueError('unexpected DWC3 coherence configuration')
    edges = deps.resolve(before)
    controllers = [t for _, t, _, a, b in edges['dmas'] if a and b]
    clients = {s for s, _, _, a, b in edges['iommus'] if a and b}
    if device not in clients:
        raise ValueError('DWC3 missing enabled IOMMU reference')
    return dict(direct_flags=sum(n == src for n, src in origins.items()),
                dwc3_own_sysdev=True, dwc3_direct_flag=True, glue_flag=False,
                enabled_iommu_clients=classify(clients, origins),
                dma_controllers=classify(set(controllers), origins),
                dma_refs_by_controller=classify(controllers, origins),
                runtime_coherence_verified=False, cache_publication_proven=False,
                dma_exclusion_proven=False)


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
