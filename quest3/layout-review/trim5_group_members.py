"""Correlate private sysfs OF links to DT06. Export only aggregate counts."""
from collections import Counter
import json

import trim5_iommu_policy as policy
import group_members as capture


def read_snapshot():
    folder = policy.ROOT / 'private-diagnostics' / capture.NAME
    manifest = json.loads((folder / 'artifact-manifest.json').read_text())

    def read(name):
        return policy.checked(folder / name, manifest[name])

    state = json.loads(read('operation.json'))
    if (read('01.stderr') or state['status'] != 'completed' or state['frozen'] is not False
            or state['completion'] != 'known' or state['remote_status'] != 0
            or state['command'] != capture.COMMAND):
        raise ValueError('incomplete membership evidence')
    data, status = capture.prior.FRAME.parse(read('01.stdout'), state['token'])
    if status:
        raise ValueError('unexpected remote status')
    return capture.parse(data)


def compare(tree, snapshot):
    groups, members, usb, channels = snapshot
    edges = policy.deps.resolve(tree)
    direct = policy.policies(tree, True)
    handles = policy.deps.handle_index(tree)
    by_node = {n: g for g, _, n in members}
    if (len(by_node) != len(members) or set(by_node.values()) != groups.keys()
            or any(g != back or not policy.deps.available(tree, n)
                   for g, back, n in members if n in tree)
            or not by_node.keys() <= tree.keys()):
        raise ValueError('ambiguous group membership')
    sizes = Counter(by_node.values())
    usb_id, core = usb
    if (by_node.get(core) != usb_id or not core.startswith(policy.USB + '/')
            or b'snps,dwc3' not in tree[core]['compatible'].split(b'\0') or core not in direct):
        raise ValueError('UDC and DWC3 membership disagree')

    matched = Counter()
    for n, gid in by_node.items():
        if n in direct:
            _, mode, kind = direct[n]
            if kind != groups[gid]:
                raise ValueError('direct policy mismatch')
            matched[mode[:-1].decode()] += 1
            continue
        # Separate observation: an iommu-map ancestor is not a direct edge.
        if not any(n.startswith(a + '/') and src and dst for a, _, _, src, dst in edges['iommu-map']):
            raise ValueError('unreviewed indirect member')
        ref, = policy.deps.cells(tree[n].get('qcom,iommu-group'))
        target = handles.get(ref)
        if (not target or not policy.deps.available(tree, target)
                or tree[target].get('qcom,iommu-dma') != b'fastmap\0'
                or groups[gid] != 'unmanaged'):
            raise ValueError('unreviewed indirect policy')
        matched['indirect_fastmap'] += 1

    controllers = {dst for _, dst, *_ in edges['dmas']}
    counts = Counter(channels)
    if len(counts) != len(controllers) or {n for _, n in counts} != controllers:
        raise ValueError('controller coverage or group changed')
    linked = []
    unconfirmed = 0
    for (gid, node), count in counts.items():
        if gid == '-':
            if node in by_node or 'iommus' in tree[node]:
                raise ValueError('unresolved direct controller')
            unconfirmed += count
        else:
            if by_node.get(node) != gid or groups[gid] != 'DMA' or node not in direct:
                raise ValueError('DMA controller membership mismatch')
            linked.append(count)
    reserves = [dst for src, dst, *_ in edges['memory-region'] if src in by_node]
    return dict(groups=len(groups), types=Counter(groups.values()), members=len(members),
                group_sizes=Counter(sizes.values()), matched_modes=matched,
                unmatched_direct_clients=len(direct.keys() - by_node.keys()),
                usb_members=sizes[usb_id], usb_default=groups[usb_id],
                channels=len(channels), linked_controller_channels=sorted(linked),
                channels_without_visible_group=unconfirmed, memory_refs=len(reserves),
                reusable_refs=sum('reusable' in tree[n] for n in reserves),
                default_cma_refs=sum('linux,cma-default' in tree[n] for n in reserves),
                runtime_dt_identity_verified=False, active_mappings_verified=False,
                dma_exclusion_proven=False)


def audit():
    policy.audit()
    snapshot = read_snapshot()
    before, after = policy.deps.trim5_inventory.archived_trees()
    report = compare(before, snapshot)
    if compare(after, snapshot) != report:
        raise ValueError('membership comparison changed')
    return report


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
