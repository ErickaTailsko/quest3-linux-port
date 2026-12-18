"""Exercise the whole membership shell on local synthetic symlinks only."""
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import tempfile

import group_members as m


def exercise(fault=None):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        prev = root / m.prior.NAME
        prev.mkdir()
        raw = json.dumps(dict(status='completed', completion='known', remote_status=0,
                              transport='existing-su', serial='fixture', frozen=False)).encode()
        (prev / 'operation.json').write_bytes(raw)
        (prev / 'artifact-manifest.json').write_text(json.dumps({'operation.json': hashlib.sha256(raw).hexdigest()}))
        sysfs = root / 'sys'
        group = sysfs / 'kernel/iommu_groups/0'
        (group / 'devices').mkdir(parents=True)
        (group / 'type').write_text('DMA\n')
        node = sysfs / 'firmware/devicetree/base/soc/usb'
        node.mkdir(parents=True)
        device = sysfs / 'devices/test'
        device.mkdir(parents=True)
        (device / 'of_node').symlink_to(node)
        (device / 'driver').symlink_to('dwc3')
        (device / 'iommu_group').symlink_to(group)
        (group / 'devices/member').symlink_to(device)
        for path in ('class/dma/channel', 'class/udc/a600000.dwc3'):
            (sysfs / path).mkdir(parents=True)
            (sysfs / path / 'device').symlink_to(device)
        calls = []

        def fake(argv, **opts):
            calls.append(1)
            assert argv[:-1] == ['/usr/bin/adb', '-s', 'fixture', 'shell', '-T']
            program, option, wire = shlex.split(argv[-1])
            assert (program, option) == ('su', '-c') and opts['timeout'] == 25
            if fault == 'timeout':
                raise subprocess.TimeoutExpired('fixture', 25, output=b'partial')
            wire = wire.replace('$(cat /proc/sys/kernel/random/boot_id)', 'fixture')
            wire = wire.replace('/sys/', str(sysfs) + '/')
            wire = wire.replace('$(id -u)', '2000' if fault == 'uid' else '0')
            wire = wire.replace('$(uname -r)', m.prior.ENGINE['RELEASE']).replace('$(getprop sys.boot_completed)', '1')
            if fault == 'boot':
                wire = wire.replace('= "$boot"', '= "changed"')
            assert '/proc/' not in wire
            proc = subprocess.run(['sh', '-c', wire], **opts)
            if fault == 'frame':
                proc.stdout = proc.stdout[:-1]
            return proc

        try:
            report = m.collect(root, consent=fault != 'consent', invoke=fake)
        except (ValueError, RuntimeError, subprocess.TimeoutExpired):
            assert fault
        else:
            assert not fault and report['usb_type'] == 'DMA' and report['channel_nodes'] == 1
            assert report['reverse_confirmed'] == report['member_nodes'] == 1
        if fault == 'consent':
            assert not calls
            return
        state = json.loads((root / m.NAME / 'operation.json').read_text())
        assert state['frozen'] == bool(fault)
        try:
            m.collect(root, consent=True, invoke=fake)
        except FileExistsError:
            pass
        else:
            raise AssertionError('replayed snapshot')
        assert len(calls) == 1


for fault in (None, 'uid', 'boot', 'frame', 'timeout', 'consent'):
    exercise(fault)
good = b'g\t0\tDMA\nm\t0\t/node\nu\t0\t/node\nd\t-\t-\nstable\t1\t1\t1\n'
assert m.parse(good)[2] == ('0', '/node')
for bad in (good[:-1], good.replace(b'm\t0', b'm\t1'), good.replace(b'u\t0', b'u\t3'),
            good.replace(b'/node', b'/../node'), b'g\t0\tDMA\n' + good, good.replace(b'd\t-', b'd\t2')):
    try:
        m.parse(bad)
    except ValueError:
        continue
    raise AssertionError('inconsistent membership accepted')
print('PASS synthetic IOMMU group links, receipt, frozen failures and no replay')
