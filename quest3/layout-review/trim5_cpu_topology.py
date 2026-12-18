"""Compare CPU, cache and PSCI declarations without exporting hardware IDs."""
from collections import Counter
import json

import trim5_dependencies as deps
from trim5_peripherals import BUILD, checked


def topology(tree):
    handles = deps.handle_index(tree)
    used = {'/cpus', '/cpus/cpu-map'}

    def refs(node, prop, count):
        values = deps.cells(tree[node].get(prop))
        if len(set(values)) != count or len(values) != count or any(i not in handles for i in values):
            raise ValueError('invalid CPU reference')
        targets = [handles[i] for i in values]
        used.update(targets)
        return targets

    psci, = [p for p, v in tree.items() if b'arm,psci-1.0' in v.get('compatible', b'').split(b'\0')]
    used.add(psci)
    if (tree[psci].get('method') != b'smc\0' or deps.cells(tree['/cpus'].get('#address-cells')) != (2,)
            or deps.cells(tree['/cpus'].get('#size-cells')) != (0,)):
        raise ValueError('unexpected CPU firmware description')
    cpus = {p for p, v in tree.items() if v.get('device_type') == b'cpu\0'}
    mapped = []
    clusters = Counter()
    for path, props in tree.items():
        if not path.startswith('/cpus/cpu-map/'):
            continue
        used.add(path)
        if 'cpu' in props:
            if path.count('/') != 4:
                raise ValueError('unexpected CPU map depth')
            mapped.extend(refs(path, 'cpu', 1))
            clusters[path.rsplit('/', 1)[0]] += 1
    if len(cpus) != 6 or set(mapped) != cpus or sorted(clusters.values()) != [2, 4]:
        raise ValueError('incomplete CPU map')
    ids, l2s, l3s, domains, states = set(), set(), set(), set(), set()
    for cpu in cpus:
        reg = deps.cells(tree[cpu].get('reg'))
        if (cpu.rsplit('/', 1)[0] != '/cpus' or len(reg) != 2
                or tree[cpu].get('enable-method') != b'psci\0'):
            raise ValueError('unexpected CPU description')
        ids.add(reg)
        l2, = refs(cpu, 'next-level-cache', 1)
        l3, = refs(l2, 'next-level-cache', 1)
        for level, node in [(2, l2), (3, l3)]:
            if deps.cells(tree[node].get('cache-level')) != (level,):
                raise ValueError('unexpected cache level')
        if 'next-level-cache' in tree[l3]:
            raise ValueError('unexpected cache chain')
        l2s.add(l2)
        l3s.add(l3)
        domain, = refs(cpu, 'power-domains', 1)
        if deps.cells(tree[domain].get('#power-domain-cells')) != (0,):
            raise ValueError('unexpected domain specifier')
        domains.add(domain)
        states.update(refs(cpu, 'cpu-idle-states', 2))
    if ([len(s) for s in (ids, l2s, l3s, domains, states)] != [6, 6, 1, 6, 4]
            or any(tree[s].get('compatible') != b'arm,idle-state\0' for s in states)
            or not all(deps.available(tree, n) for n in used)):
        raise ValueError('unexpected CPU topology or availability')
    return {n: tree[n] for n in used}


def audit():
    cfg = checked(BUILD / '.config',
                  '837d3180318f588ee6abb08dee4685ccc3c00d06403a44dbdbd4071f6121ecf0')
    options = {'SMP', 'HOTPLUG_CPU', 'CPU_IDLE', 'ARM_PSCI_CPUIDLE', 'ARM_PSCI_FW', 'GENERIC_ARCH_TOPOLOGY'}
    if not {b'CONFIG_NR_CPUS=6', *(f'CONFIG_{k}=y'.encode() for k in options)} <= set(cfg.splitlines()):
        raise ValueError('unexpected trim5 SMP config')
    before, after = deps.trim5_inventory.archived_trees()
    deps.trim5_inventory.review(before, after)
    if topology(before) != topology(after):
        raise ValueError('changed CPU dependencies')
    return dict(cpus=6, cluster_sizes=[2, 4], private_l2=6, shared_l3=1, power_domains=6,
                idle_states=4, psci_compatible='1.0', method='smc',
                firmware_runtime_verified=False, secondary_shutdown_proven=False)


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
