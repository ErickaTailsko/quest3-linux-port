"""Offline QSMMUv500 policy review. DT clients are not runtime groups."""
from collections import Counter
import json
import sys

import trim5_dependencies as deps
from trim5_peripherals import BUILD, ROOT, USB, checked

sys.path.insert(0, str(ROOT / 'quest3/device-tools'))
import domain_snapshot


def policies(tree, fast):
    handles = deps.handle_index(tree)
    modes = {b'default\0': 'DMA', b'atomic\0': 'DMA', b'disabled\0': 'identity',
             b'bypass\0': 'unmanaged', b'fastmap\0': 'unmanaged' if fast else 'DMA'}
    clients = {}
    for src, dst, _, enabled, provider in deps.resolve(tree)['iommus']:
        if not enabled or not provider:
            continue
        if b'qcom,qsmmu-v500' not in tree[dst].get('compatible', b'').split(b'\0'):
            raise ValueError('unreviewed SMMU provider')
        node = src
        if 'qcom,iommu-group' in tree[src]:
            handle, = deps.cells(tree[src]['qcom,iommu-group'])
            node = handles.get(handle)
            if not node or not deps.available(tree, node):
                raise ValueError('unresolved or unavailable policy node')
        mode = tree[node].get('qcom,iommu-dma', b'default\0')
        if mode not in modes:
            raise ValueError('unreviewed domain policy')
        clients[src] = (node, mode, modes[mode])
    return clients


def observation():
    folder = ROOT / 'private-diagnostics' / domain_snapshot.NAME
    manifest = json.loads((folder / 'artifact-manifest.json').read_text())
    state = json.loads(checked(folder / 'operation.json', manifest['operation.json']))
    raw = checked(folder / '01.stdout', manifest['01.stdout'])
    if (checked(folder / '01.stderr', manifest['01.stderr']) or state['status'] != 'completed'
            or state['completion'] != 'known' or state['remote_status'] != 0
            or state['frozen'] is not False or state['command'] != domain_snapshot.COMMAND):
        raise ValueError('incomplete domain observation')
    payload, status = domain_snapshot.FRAME.parse(raw, state['token'])
    report = domain_snapshot.parse(payload)
    if status or report != state['report']:
        raise ValueError('inconsistent domain receipt')
    return report


def audit():
    kernel = ROOT / '.work/kernel/drivers/iommu'
    checked(kernel / 'arm/arm-smmu/arm-smmu-qcom.c',
            '23151daa4dde7a83d4863441e3ddbfd43ab27858e9fa40fc2111a362a509900e')
    checked(kernel / 'iommu.c', 'e14d6f230446281e526e271b49d82b9dd4c356a6873e74e9efdf3719ccb7d24b')
    stock = checked(ROOT / 'quest3/configs/stock-device.config',
                    'fa0342f1b1dc12d2a723ecb1e390877b31f729480ad8328a89c1b5ae6b1f9a99')
    trim = checked(BUILD / '.config',
                   '837d3180318f588ee6abb08dee4685ccc3c00d06403a44dbdbd4071f6121ecf0')
    for cfg, linkage in ((stock, b'm'), (trim, b'y')):
        if not {b'CONFIG_ARM_SMMU=' + linkage, b'CONFIG_IOMMU_IO_PGTABLE_FAST=y',
                b'CONFIG_QCOM_IOMMU_UTIL=' + linkage}.issubset(cfg.splitlines()):
            raise ValueError('unexpected SMMU profile')
    before, after = deps.trim5_inventory.archived_trees()
    deps.compare(before, after)
    clients = policies(before, True)
    if clients != policies(after, True):
        raise ValueError('changed per-client policy')
    pools = {p: v['qcom,iommu-dma-addr-pool'] for p, v in before.items() if 'qcom,iommu-dma-addr-pool' in v}
    if pools != {p: v['qcom,iommu-dma-addr-pool'] for p, v in after.items() if 'qcom,iommu-dma-addr-pool' in v}:
        raise ValueError('changed DMA address pool declarations')
    usb, = [s for s in clients if s.startswith(USB + '/') and
            b'snps,dwc3' in before[s].get('compatible', b'').split(b'\0')]
    memory = {s for s, v in before.items() if 'memory-region' in v}
    observed = observation()
    return dict(dt_clients=len(clients), group_overrides=sum(s != v[0] for s, v in clients.items()),
                dt_modes=Counter(mode[:-1].decode() for _, mode, _ in clients.values()),
                requested_types=Counter(kind for _, _, kind in clients.values()),
                client_address_pools=len(clients.keys() & pools.keys()),
                clients_with_memory_region=len(clients.keys() & memory),
                clients_below_memory_consumers=sum(any(s.startswith(m + '/') for m in memory)
                                                   for s in clients),
                usb_policy=clients[usb][1][:-1].decode(), usb_requested=clients[usb][2],
                usb_observed=observed['usb_default'], observed_groups=observed['groups'],
                observed_types=observed['default_types'], membership_verified=False,
                active_mappings_verified=False, dma_exclusion_proven=False)


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
