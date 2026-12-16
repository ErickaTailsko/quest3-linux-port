#!/usr/bin/env python3
"""Synthetic consumer wiring negatives, never a runtime owner attribution."""
import copy
import importlib.util
from pathlib import Path
import struct

spec = importlib.util.spec_from_file_location('consumer_review',
                                             Path(__file__).with_name('review.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
u32 = lambda n: struct.pack('>I', n)
nodes = {'/': {}, '/reserved-memory': {},
         m.DEFAULT: {'phandle': u32(1)},
         '/reserved-memory/dedicated@deadbeef': {'phandle': u32(2)},
         '/soc': {},
         '/soc/dma@0': {'compatible': b'qcom,iommu-dma\0', 'memory-region': u32(1)},
         '/soc/heaps': {'compatible': b'qcom,dma-heaps\0'},
         '/soc/heaps/consumer': {'qcom,dma-heap-name': b'qcom,example\0',
                                'qcom,dma-heap-type': u32(2), 'memory-region': u32(2)}}
config = ('CONFIG_QCOM_DMABUF_HEAPS=m\nCONFIG_QCOM_DMABUF_HEAPS_CMA=y\n'
          'CONFIG_DMA_COHERENT_POOL=y\nCONFIG_QCOM_IOMMU_UTIL=m\n')
r = m.analyze(nodes, config)
assert r['qcom_cma_heap_count'] == 1 and not r['qcom_cma_heaps_linked_to_default']
assert r['qcom_cma_heaps_configured'] and not r['generic_dmabuf_cma_heap_enabled']
assert r['default_cma_direct_dt_consumers'][0]['node'] == '/soc/dma'
assert r['qcom_dt_heaps'][0]['memory_regions'] == ['/reserved-memory/dedicated']
for key in ('current_reservations_identified', 'current_driver_binding_confirmed',
            'free_window_measured', 'dedicated_pools_may_be_borrowed', 'allocation_authorized'):
    assert r[key] is False
changed = copy.deepcopy(nodes)
changed['/soc/heaps/consumer']['memory-region'] = u32(1)
assert m.analyze(changed, config)['qcom_cma_heaps_linked_to_default'] == 1
changed['/soc/heaps']['status'] = b'disabled\0'
assert m.analyze(changed, config)['qcom_cma_heap_count'] == 0
changed = copy.deepcopy(nodes)
del changed['/soc/heaps/consumer']['memory-region']
assert m.analyze(changed, config)['qcom_dt_heaps'][0]['source_binding'] == 'no-memory-region-no-implicit-fallback'
for path, key, value in (
        (m.DEFAULT, 'phandle', b'x'),
        (m.DEFAULT, 'linux,phandle', u32(3)),
        ('/reserved-memory/dedicated@deadbeef', 'phandle', u32(1)),
        ('/soc/dma@0', 'memory-region', b'x'),
        ('/soc/dma@0', 'memory-region', u32(999)),
        ('/soc/heaps/consumer', 'memory-region', u32(2) + u32(1)),
        ('/soc/heaps/consumer', 'qcom,dma-heap-type', b''),
        ('/soc/heaps/consumer', 'qcom,dma-heap-name', b'not-terminated')):
    bad = copy.deepcopy(nodes)
    bad[path][key] = value
    try:
        m.analyze(bad, config)
    except ValueError:
        pass
    else:
        raise AssertionError((path, key))
print('PASS CMA consumers: explicit/dedicated/default wiring, no implicit heap fallback, parent status, malformed refs and no runtime ownership claims')
