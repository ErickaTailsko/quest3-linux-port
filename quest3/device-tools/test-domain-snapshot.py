"""Run the shell only against synthetic files and a fake transport."""
import hashlib
import json
import shlex
from pathlib import Path
import subprocess
import tempfile

import domain_snapshot as d


def exercise(fault=None, transport='direct'):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        prior = root / d.PREVIOUS
        prior.mkdir()
        (prior / 'operation.json').write_text(json.dumps(dict(
            serial='fixture', status='completed', completion='known', remote_status=0,
            frozen=fault == 'frozen')))
        digest = hashlib.sha256((prior / 'operation.json').read_bytes()).hexdigest()
        (prior / 'artifact-manifest.json').write_text(json.dumps({
            'operation.json': '0'*64 if fault == 'journal' else digest}))
        sysfs = root / 'sys'
        groups = sysfs / 'kernel/iommu_groups'
        for i in range(65 if fault == 'limit' else 4):
            (groups / str(i)).mkdir(parents=True)
        (groups / '0/type').write_text('invalid\n' if fault == 'type' else 'DMA\n')
        (groups / '1/type').write_text('identity\n')
        usb = sysfs / 'class/udc/a600000.dwc3/device'
        wd = sysfs / 'bus/platform/devices/hypervisor:qcom,gh-watchdog'
        usb.mkdir(parents=True)
        wd.mkdir(parents=True)
        (usb / 'driver').symlink_to('dwc3')
        (usb / 'iommu_group').symlink_to(groups / '0')
        (wd / 'driver').symlink_to('other' if fault == 'unbound' else 'gh-watchdog')
        (wd / 'disable').write_text('2\n' if fault == 'flag' else '0\n')
        calls = []

        def fake(argv, **opts):
            calls.append(1)
            assert argv[:-1] == ['/usr/bin/adb', '-s', 'fixture', 'shell', '-T']
            assert opts['timeout'] == 25 and opts['input'] == b''
            wire = argv[-1]
            if transport == 'existing-su':
                # Decode the remote shell argument without invoking su on the host.
                program, option, wire = shlex.split(wire)
                assert (program, option) == ('su', '-c')
            state = json.loads((root / d.NAME / 'operation.json').read_text())
            assert state['transport'] == transport and state['frozen']
            assert wire == d.FRAME.render(d.COMMAND, state['token'])
            if fault in ('absent', 'denied'):
                return subprocess.CompletedProcess(argv, 127 if fault == 'absent' else 1,
                                                   b'', b'simulated refusal')
            if fault == 'timeout':
                raise subprocess.TimeoutExpired('mock', 25, output=b'partial')
            wire = wire.replace('$(cat /proc/sys/kernel/random/boot_id)', 'fixture')
            wire = wire.replace('/sys/', str(sysfs) + '/')
            wire = wire.replace('$(id -u)', '2000' if fault == 'uid' else '0')
            wire = wire.replace('$(uname -r)', d.ENGINE['RELEASE'])
            wire = wire.replace('$(getprop sys.boot_completed)', '1')
            if fault == 'boot':
                wire = wire.replace('= "$boot"', '= "different"')
            assert '/proc/' not in wire
            mock = '''cat() {
                case "$1" in
                    */3/type) echo 'Permission denied' >&2; return 1;;
                    *) command cat "$1";;
                esac
            }
            '''
            result = subprocess.run(['sh', '-c', mock + wire], **opts)
            if fault == 'frame':
                result.stdout = result.stdout[:-1]
            if fault == 'count':
                result.stdout = result.stdout.replace(b'count=4', b'count=3')
            return result

        try:
            report = d.collect(root, consent=fault != 'consent', transport=transport, invoke=fake)
        except (ValueError, RuntimeError, subprocess.TimeoutExpired):
            assert fault not in (None, 'unbound')
        else:
            assert fault in (None, 'unbound')
            assert report['usb_default'] == 'DMA'
            assert report['driver_flag'] == ('unconfirmed' if fault else 'enabled')
            assert all(report['default_types'][k] == 1 for k in ['DMA', 'identity', 'missing', 'denied'])
        if fault in ('consent', 'frozen', 'journal', 'mode'):
            assert not calls and not (root / d.NAME).exists()
            return
        state = json.loads((root / d.NAME / 'operation.json').read_text())
        assert state['frozen'] == (fault not in (None, 'unbound'))
        if fault in ('absent', 'denied', 'timeout'):
            assert 'completion' not in state and 'report' not in state
        if fault == 'timeout':
            assert (root / d.NAME / '01.stdout').read_bytes() == b'partial'
        try:
            other = 'existing-su' if transport == 'direct' else 'direct'
            d.collect(root, consent=True, transport=other, invoke=fake)
        except FileExistsError:
            pass
        else:
            raise AssertionError('replay accepted')
        assert len(calls) == 1


for mode in ('direct', 'existing-su'):
    for fault in (None, 'unbound', 'consent', 'frozen', 'journal', 'timeout', 'uid', 'boot',
                  'flag', 'limit', 'type', 'frame', 'count'):
        exercise(fault, mode)
exercise('absent', 'existing-su')
exercise('denied', 'existing-su')
exercise('mode', 'auto')
print('PASS direct and simulated su snapshots, refusal, freeze and cross-mode replay')
