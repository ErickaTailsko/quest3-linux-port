"""Aggregate declared DMA paths only; never print private DT identifiers."""
from collections import Counter, defaultdict
import json

import trim5_dependencies as deps
from trim5_peripherals import USB


def routes(tree, usb):
    edges = deps.resolve(tree)
    direct = defaultdict(set)
    enabled = defaultdict(set)
    for source, target, _, src_ok, dst_ok in edges['iommus']:
        direct[source].add(target)
        if src_ok and dst_ok:
            enabled[source].add(target)

    usb_targets = {target for source, targets in enabled.items()
                   if source == usb or source.startswith(usb + '/') for target in targets}
    counts = Counter()
    controllers = set()
    clients = set()
    for source, controller, _, src_ok, dst_ok in edges['dmas']:
        controllers.add(controller)
        if not (src_ok and dst_ok):
            continue
        clients.add(source)
        if not direct.get(controller):
            counts['no_direct_iommus'] += 1
        elif not enabled.get(controller):
            counts['no_enabled_provider'] += 1
        else:
            counts['enabled_provider'] += 1
            if enabled[controller] & usb_targets:
                counts['provider_also_declared_by_usb'] += 1

    users = defaultdict(set)
    for source, pool, *_ in edges['memory-region']:
        users[pool].add(source)
    shared = {pool for pool, sources in users.items() if len(sources) > 1}
    return dict(controllers=len(controllers), controllers_with_iommus=len(controllers & direct.keys()),
                enabled_clients=len(clients), enabled_dma_references=dict(counts),
                usb_enabled_providers=len(usb_targets),
                distinct_reservations=len(users), multiple_consumers=len(shared),
                multiple_reusable=sum('reusable' in tree[p] for p in shared),
                multiple_no_map=sum('no-map' in tree[p] for p in shared),
                same_node_iommus_refs=sum(s in direct for s, *_ in edges['memory-region']),
                shared_domain_verified=False, dma_exclusion_proven=False)


def audit():
    before, after = deps.trim5_inventory.archived_trees()
    deps.compare(before, after)  # exact edges and reservations, not just totals
    result = routes(before, USB)
    if result != routes(after, USB):
        raise ValueError('changed DMA paths')
    return result


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
