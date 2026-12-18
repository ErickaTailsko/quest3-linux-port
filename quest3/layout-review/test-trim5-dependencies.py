"""Synthetic reference tests; no archived tree or device required."""
import struct

from trim5_dependencies import resolve
from trim5_dma_routes import routes
from trim5_dma_coherence import classify, origin, usb_device
from trim5_iommu_policy import policies
from trim5_peripherals import graph, watchdog_route, USB, WDT


def words(*values):
    return struct.pack(f'>{len(values)}I', *values)


tree = {
    '/': {},
    '/bus': {'status': b'disabled\0'},
    '/bus/dev': {'iommus': words(1, 1, 1, 2, 1), 'dmas': words(3, 1),
                 'memory-region': words(4), 'iommu-map': words(0, 2, 1, 4)},
    '/a': {'phandle': words(1), '#iommu-cells': words(2)},
    '/b': {'linux,phandle': words(2), '#iommu-cells': words(1)},
    '/c': {'phandle': words(3), '#dma-cells': words(1)},
    '/reserved-memory': {},
    '/reserved-memory/pool': {'phandle': words(4)},
}
edges = resolve(tree)
assert [x[1] for x in edges['iommus']] == ['/a', '/b']
assert edges['iommu-map'][0][1] == '/b'
assert all(not a and b for rows in edges.values() for _, _, _, a, b in rows)
for node, key, value in [
    ('/bus/dev', 'iommus', words(1, 1)), ('/bus/dev', 'iommus', words(99)),
    ('/bus/dev', 'dmas', b'\0'), ('/bus/dev', 'memory-region', words(2)),
    ('/bus/dev', 'iommu-map', words(0, 2, 1)), ('/bus/dev', 'iommu-map', words(0, 2, 1, 0)),
    ('/c', 'phandle', words(1)), ('/a', 'linux,phandle', words(3)),
    ('/b', '#iommu-cells', words(1, 1)),
]:
    try:
        resolve({**tree, node: {**tree[node], key: value}})
    except ValueError:
        continue
    raise AssertionError('invalid dependency accepted')
print('PASS DT references, mixed specifiers, disabled ancestor and malformed controls')

policy_tree = {
    '/': {},
    '/provider': {'phandle': words(1), '#iommu-cells': words(1), 'compatible': b'qcom,qsmmu-v500\0'},
    '/group': {'phandle': words(2), 'qcom,iommu-dma': b'fastmap\0'},
    '/client': {'iommus': words(1, 7, 1, 8), 'qcom,iommu-group': words(2),
                'qcom,iommu-dma': b'disabled\0'},
    '/second': {'iommus': words(1, 9), 'qcom,iommu-group': words(2)},
    '/inactive': {'iommus': words(1, 10), 'status': b'disabled\0'},
}
assert policies(policy_tree, True) == {k: ('/group', b'fastmap\0', 'unmanaged')
                                      for k in ('/client', '/second')}
assert policies(policy_tree, False)['/client'][2] == 'DMA'
for mode, expected in [(b'disabled\0', 'identity'), (b'bypass\0', 'unmanaged'), (b'atomic\0', 'DMA')]:
    changed = {**policy_tree, '/group': {'phandle': words(2), 'qcom,iommu-dma': mode}}
    assert policies(changed, True)['/client'][2] == expected
assert policies({**policy_tree, '/group': {'phandle': words(2)}}, True)['/client'][2] == 'DMA'
for node, key, value in [
    ('/provider', 'compatible', b'other\0'), ('/client', 'qcom,iommu-group', words(9)),
    ('/group', 'status', b'disabled\0'), ('/group', 'qcom,iommu-dma', b'unreviewed\0'),
]:
    try:
        policies({**policy_tree, node: {**policy_tree[node], key: value}}, True)
    except ValueError:
        continue
    raise AssertionError('unexpected QSMMU policy accepted')
print('PASS QSMMU policy selection, shared groups, repeated streams and malformed controls')

dma = {**tree, '/bus': {}, '/usb': {}, '/usb/core': {'iommus': words(2, 8)},
       '/c': {**tree['/c'], 'iommus': words(2, 4, 2, 5)},
       '/other': {'memory-region': words(4, 4)}}
result = routes(dma, '/usb')
assert result['enabled_dma_references'] == {'enabled_provider': 1, 'provider_also_declared_by_usb': 1}
assert result['multiple_consumers'] == 1
assert routes(tree, '/usb')['enabled_dma_references'] == {}
assert routes({**dma, '/c': tree['/c']}, '/usb')['enabled_dma_references'] == {'no_direct_iommus': 1}
disabled = {**dma, '/b': {**dma['/b'], 'status': b'disabled\0'}}
assert routes(disabled, '/usb')['enabled_dma_references'] == {'no_enabled_provider': 1}
assert routes(dma, '/us')['usb_enabled_providers'] == 0
assert routes({**dma, '/other': {}}, '/usb')['multiple_consumers'] == 0
assert routes({**dma, '/bus/dev': {}}, '/usb')['multiple_consumers'] == 0
print('PASS DMA controller paths, provider availability and distinct consumers')

bus = {'/': {}, '/usb': {'dma-coherent': b''},
       '/usb/core': {'compatible': b'snps,dwc3\0'}, '/other': {}}
assert usb_device(bus, '/usb') == ('/usb/core', '/usb/core')
assert classify(bus, {n: origin(bus, n) for n in bus}) == dict(direct=1, inherited=1, absent=2)
bus['/usb/core']['linux,sysdev_is_parent'] = b''
assert usb_device(bus, '/usb')[1] == '/usb'
bus['/usb/core']['dma-coherent'] = b''
assert origin(bus, '/usb/core') == '/usb/core'
for props in [{'interconnect-names': b'cpu\0dma-mem\0'}, {'dma-coherent': words(1)}]:
    try:
        origin({**bus, '/usb/core': props}, '/usb/core')
    except ValueError:
        continue
    raise AssertionError('unsupported coherence lookup accepted')
print('PASS OF coherence ancestry, DWC3 sysdev selection and unsupported paths')

usb_tree = {
    '/': {'interrupt-parent': words(7)},
    '/soc': {},
    USB: {'clocks': words(8, 42), 'interrupts-extended': words(7, 1, 2, 3)},
    '/timer': {'compatible': WDT + b'\0', 'interrupts': words(0, 1, 2)},
    '/irq': {'phandle': words(7), '#interrupt-cells': words(3)},
    '/clk': {'phandle': words(8), '#clock-cells': words(1)},
}
watchdog, links = graph(usb_tree)
assert watchdog == '/timer' and len(links) == 3
assert ('/timer', 'interrupts', '/irq', (0, 1, 2)) in links
for node, key, value in [
    ('/timer', 'interrupts', words(1)), ('/soc', 'status', b'disabled\0'),
    ('/clk', 'status', b'disabled\0'), (USB, 'clocks', words(8)),
    ('/', 'interrupt-parent', words(9)), (USB, 'interrupts-extended', words(7, 1)),
]:
    try:
        graph({**usb_tree, node: {**usb_tree[node], key: value}})
    except ValueError:
        continue
    raise AssertionError('invalid peripheral tree accepted')
print('PASS USB and watchdog references, inherited interrupts and invalid providers')

platform = dict(usb_tree)
platform['/hypervisor'] = {'compatible': b'qcom,gunyah-hypervisor\0simple-bus\0'}
platform['/hypervisor/timer'] = platform.pop('/timer')
platform['/irq'] = {**platform['/irq'], 'compatible': b'arm,gic-v3\0', 'interrupt-controller': b''}
wd, links = graph(platform)
assert watchdog_route(platform, wd, links)[1] == '/irq'
for node, key, value in [
    ('/hypervisor', 'compatible', b'qcom,gunyah-hypervisor\0'),
    ('/hypervisor', 'compatible', b'simple-bus\0'),
    ('/irq', 'compatible', b'other\0'), ('/irq', 'interrupt-controller', words(1)),
    (wd, 'interrupts', words(0, 1, 2, 0, 2, 3)),
]:
    changed = {**platform, node: {**platform[node], key: value}}
    try:
        watchdog_route(changed, *graph(changed))
    except ValueError:
        continue
    raise AssertionError('unexpected watchdog route accepted')
print('PASS Gunyah parent and GICv3 route checks')
