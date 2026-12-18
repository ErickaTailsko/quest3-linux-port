"""Synthetic CPU graph and virtual console controls. No private inputs."""
from pathlib import Path
import struct
import sys

from trim5_cpu_topology import topology

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'usb-trim'))
import smp_fixture


def words(*values):
    return struct.pack(f'>{len(values)}I', *values)


def reject(check, data):
    try:
        check(data)
    except ValueError:
        return
    raise AssertionError('inconsistent SMP evidence accepted')


tree = {'/': {}, '/cpus': {'#address-cells': words(2), '#size-cells': words(0)},
        '/cpus/cpu-map': {}, '/psci': {'compatible': b'arm,psci-1.0\0', 'method': b'smc\0'},
        '/l3': {'phandle': words(30), 'cache-level': words(3)}}
for i in range(4):
    tree[f'/idle{i}'] = {'phandle': words(40+i), 'compatible': b'arm,idle-state\0'}
for i in range(6):
    cluster = f'/cpus/cpu-map/cluster{int(i >= 4)}'
    tree[cluster] = {}
    tree[f'{cluster}/core{i}'] = {'cpu': words(i+1)}
    tree[f'/cpus/core{i}'] = {'device_type': b'cpu\0', 'reg': words(0, i), 'enable-method': b'psci\0',
                             'phandle': words(i+1), 'next-level-cache': words(10+i),
                             'cpu-idle-states': words(40+i%4, 40+(i+1)%4), 'power-domains': words(20+i)}
    tree[f'/l2-{i}'] = {'phandle': words(10+i), 'cache-level': words(2), 'next-level-cache': words(30)}
    tree[f'/power{i}'] = {'phandle': words(20+i), '#power-domain-cells': words(0)}
topology(tree)
for path, key, value in [
    ('/psci', 'method', b'hvc\0'), ('/cpus/core0', 'reg', words(0, 1)),
    ('/cpus/core0', 'power-domains', words(21)), ('/cpus/core0', 'cpu-idle-states', words(40, 40)),
    ('/cpus/core1', 'next-level-cache', words(10)), ('/l3', 'next-level-cache', words(30)),
    ('/cpus/cpu-map/cluster0/core1', 'cpu', words(1)), ('/cpus', 'status', b'disabled\0'),
]:
    reject(topology, {**tree, path: {**tree[path], key: value}})

log = (b'psci: PSCIv1.1 detected in firmware.\n' +
       b''.join(f'CPU{i}: Booted secondary processor test\n'.encode() for i in [2, 1, 3, 4, 5]) +
       b'SMP: Total of 6 processors activated.\nRun /init as init process\n'
       b'q3-ram: VM CPU masks possible=0-5 present=0-5 online=0-5\nq3-ram: FAILED: DT-role\n')
smp_fixture.verify(log)
for bad in (log.replace(b'CPU5', b'CPU4'), log.replace(b'online=0-5', b'online=0-4'),
            log.replace(b'PSCIv1.1', b'PSCIv0.2'), log + log, log + b'SMP: Total of 2 processors activated.'):
    reject(smp_fixture.verify, bad)
print('PASS CPU graph, cache dependencies, PSCI and virtual SMP milestones')
