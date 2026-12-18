"""Exercise the two shells and disconnect boundary without ADB."""
import json
from pathlib import Path
import subprocess
import tempfile

import next_boot as n

OLD = '12345678-1234-1234-1234-123456789abc'
NEW = '22345678-1234-1234-1234-123456789abc'


def exercise(fault=None, payload=b'previous\n\x00\xff', visibility=False, extended=False):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        out = root / (n.EXTENDED if extended else 'trim5-next-console-02' if visibility else n.NAME)
        if extended:
            (root / 'trim5-next-console-02').mkdir()
        record = root / 'pstore/console-ramoops-0'
        record.parent.mkdir()
        if visibility:
            (root / n.NAME).mkdir()
        if payload is not None:
            record.write_bytes(payload)
        calls = []
        notices = []
        now = 0
        capture = 4 if extended else 3

        def fake(argv, **opts):
            nonlocal now
            assert argv[:3] == ['/usr/bin/adb', '-s', 'fixture']
            calls.append(argv)
            i = len(calls)
            assert opts['timeout'] == ((15, 300, 180, 15) if extended else (15, 120, 120))[i-1]
            assert len(notices) == int(i > 1)
            if fault == f'timeout{i}':
                now += opts['timeout'] * 10**9
                raise subprocess.TimeoutExpired(['fixture'], opts['timeout'], output=b'partial')
            if i == 2 or (extended and i == 3):
                assert argv[3:] == ['wait-for-disconnect' if i == 2 else 'wait-for-device']
                now += (138 if extended and i == 2 else 10) * 10**9
                return subprocess.CompletedProcess(argv, 0, b'', b'')
            assert argv[3:-1] == (['shell', '-T'] if i == 1 or extended else ['wait-for-device', 'shell', '-T'])
            boot = OLD if i == 1 or fault == 'cable' else NEW
            if fault == 'malformed' and i == capture:
                boot = 'invalid'
            wire = argv[-1].replace('$(id -u)', '2000').replace('$(uname -r)', n.ENGINE['RELEASE'])
            wire = wire.replace('$(getprop sys.boot_completed)', '1' if i == 1 else '0')
            wire = wire.replace('cat /proc/sys/kernel/random/boot_id', 'echo ' + boot)
            wire = wire.replace('/sys/fs/pstore/console-ramoops-0', str(record))
            wire = wire.replace('ls -1A /sys/fs/pstore', f'ls -1A {record.parent}')
            wire = wire.replace("grep -q ' /sys/fs/pstore pstore ' /proc/self/mounts",
                                f'touch {root}/access')
            p = subprocess.run(['sh', '-c', wire], **opts)
            if fault == f'frame{i}':
                p.stdout = p.stdout[:-1]
            if fault == 'stale' and i == capture:
                p.stdout = p.stdout.replace(NEW.encode(), OLD.encode())
            return p

        def run():
            expected = (NEW if fault == 'wrong_baseline' else OLD) + '\n'
            return n.collect(root, 'fixture', consent=True, invoke=fake, visibility=visibility,
                             expected_boot=expected.encode() if extended else None, clock=lambda: now,
                             ready=lambda: notices.append(True))

        try:
            result = run()
        except (RuntimeError, ValueError, subprocess.TimeoutExpired):
            assert fault and not (out / 'console.bin').exists()
            state = json.loads((out / 'operation.json').read_text())
            assert state['frozen'] and state['status'] == 'stopped'
            if fault == 'wrong_baseline':
                assert not notices
            if extended and fault.startswith('timeout'):
                assert state['stopped_at'] == ('baseline', 'disconnect', 'reconnect', 'capture')[len(calls)-1]
                assert state['events'][-1]['remote_shell'] == (len(calls) in (1, 4))
            if fault in ('cable', 'malformed'):
                assert not (root / 'access').exists() and state['events'][-1]['remote_status'] == 33
        else:
            assert not fault and result['changed_boot'] and not result['consecutive_boots_proven']
            assert not result['retention_proven'] and not result['before_consumers_proven']
            if extended:
                events = json.loads((out / 'operation.json').read_text())['events']
                assert events[1]['end_ns'] - events[1]['start_ns'] == 138 * 10**9
                assert events[3]['start_ns'] == 148 * 10**9
            if visibility:
                assert result['listing'] == ('target' if payload else 'empty')
                assert result['lookup'] == ('present' if payload else 'not_found')
            if payload:
                assert (out / 'console.bin').read_bytes() == payload
            else:
                assert result['record'] == 'unconfirmed'
        try:
            run()
        except FileExistsError:
            pass
        else:
            raise AssertionError('replayed')
        assert len(calls) == {'frame1': 1, 'wrong_baseline': 1, 'timeout1': 1,
                              'timeout2': 2, 'timeout3': 3}.get(fault, capture)


if __name__ == '__main__':
    for visibility in (False, True):
        exercise(visibility=visibility)
        exercise(payload=None, visibility=visibility)
        for case in ('timeout1', 'timeout2', 'timeout3', 'frame1', 'frame3', 'cable', 'malformed', 'stale'):
            exercise(case, visibility=visibility)
    for case in (None, 'wrong_baseline', 'timeout1', 'timeout2', 'timeout3', 'timeout4',
                 'frame1', 'frame4', 'cable', 'malformed', 'stale'):
        exercise(case, visibility=True, extended=True)
    exercise(payload=None, visibility=True, extended=True)
    print('PASS simulated boot boundary, 138s delay, cable reconnect, failed frames, timeouts, no replay')
