"""Local shell fixture and fake transport. Never run ADB."""
import base64
from pathlib import Path
import subprocess
import tempfile

import early_console as c


def fixture(folder, payload, completed=''):
    path = folder / 'record'
    if payload is not None:
        path.write_bytes(payload)
    cmd = c.COMMAND
    for old, new in (
        ('$(id -u)', '2000'), ('$(uname -r)', c.ENGINE['RELEASE']),
        ('$(cat /proc/sys/kernel/random/boot_id)', '12345678-1234-1234-1234-123456789abc'),
        ('$(getprop sys.boot_completed)', completed),
        ('/sys/fs/pstore/console-ramoops-0', str(path)),
        ("grep -q ' /sys/fs/pstore pstore ' /proc/self/mounts", 'true'),
    ):
        assert old in cmd
        cmd = cmd.replace(old, new)
    return cmd


def exercise(payload, fault=None, completed=''):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        cmd = fixture(root, payload, completed)
        calls = []

        def fake(argv, **opts):
            calls.append(argv)
            assert argv[1:6] == ['-s', 'fixture', 'wait-for-device', 'shell', '-T']
            assert opts['timeout'] == 60 and c.COMMAND in argv[-1]
            if fault == 'timeout':
                raise subprocess.TimeoutExpired(['fixture'], 60, output=b'partial')
            wire = argv[-1].replace(c.COMMAND, cmd)
            if fault == 'boot':
                wire = wire.replace('= "$boot"', '= "other"')
            if fault == 'uid':
                wire = wire.replace('test "2000"', 'test "0"')
            p = subprocess.run(['sh', '-c', wire], **opts)
            if fault == 'frame':
                p.stdout = p.stdout[:-1]
            if fault == 'length':
                p.stdout = p.stdout.replace(b'bytes=3\n', b'bytes=4\n')
            if fault == 'content':
                p.stdout = p.stdout.replace(base64.b64encode(payload), b'@@@@')
            return p

        out = root / 'trim5-early-console-01'
        try:
            result = c.collect(root, 'fixture', consent=True, invoke=fake)
        except (RuntimeError, ValueError, subprocess.TimeoutExpired):
            assert fault and not (out / 'console.bin').exists()
            assert c.json.loads((out / 'operation.json').read_text())['frozen']
        else:
            assert not fault and not result['before_consumers_proven'] and not result['retention_proven']
            assert result['completed_before'] == (completed or 'unknown')
            if payload:
                assert (out / 'console.bin').read_bytes() == payload
                assert result['sha256'] == c.hashlib.sha256(payload).hexdigest()
            else:
                assert result['record'] == 'unconfirmed' and not (out / 'console.bin').exists()
        try:
            c.collect(root, 'fixture', consent=True, invoke=fake)
        except FileExistsError:
            pass
        else:
            raise AssertionError('replayed')
        assert len(calls) == 1


if __name__ == '__main__':
    exercise(None)
    exercise(bytes(range(256)) * 512, completed='1')
    exercise(b'\x00\nERIS_CMA_DONE binary\xff', completed='0')
    for fault in ('timeout', 'frame', 'boot', 'uid', 'length', 'content'):
        exercise(b'abc', fault)
    exercise(b'', 'empty')
    exercise(bytes(c.LIMIT + 1), 'oversized')
    print('PASS early console: binary, missing, limits, timeline, framing, timeout and no replay')
