"""Local fixtures only: no ADB and no writes outside temporary directories."""
from pathlib import Path
import runpy
import subprocess
import tempfile

import console_visibility as v

fixture = runpy.run_path(str(Path(__file__).with_name('test-early-console.py')))['fixture']


def check(payload, expected, fault='', completed=''):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        folder = root / 'pstore'
        folder.mkdir()
        command = v.assemble(fixture(root, payload, completed))
        record = folder / 'console-ramoops-0'
        if payload is not None:
            (root / 'record').rename(record)
        command = command.replace(str(root / 'record'), str(record))
        command = command.replace('ls -1A /sys/fs/pstore', f'ls -1A {folder}')
        if fault == 'denied':
            command = command.replace('stat -c %a "$file"', 'sh -c "echo Permission denied; exit 1"')
        elif fault == 'listing':
            command = command.replace(f'ls -1A {folder}', 'sh -c "echo Permission denied; exit 1"')
        elif fault == 'race':
            command = command.replace('exec 3>&1', 'rm "$file"\n        exec 3>&1')
        elif fault == 'after':
            command = command.replace('exec 3>&-', 'exec 3>&-\n        rm "$file"')
        elif fault == 'link':
            record.symlink_to(root / 'absent')
        elif fault == 'other':
            (folder / 'private-other-name').touch()
        elif fault == 'failed_encoder':
            command = command.replace('base64 || exit 28', 'false || exit 28')
        proc = subprocess.run(['sh', '-c', command], capture_output=True, timeout=5)
        assert b'private-other-name' not in proc.stdout and str(root).encode() not in proc.stdout
        if isinstance(expected, int):
            assert proc.returncode == expected
            return
        assert proc.returncode == 0 and not proc.stderr
        report, data = v.parse(proc.stdout)
        assert (report['lookup'], report['opened'], report['listing']) == expected
        assert not report['atomic_snapshot'] and not report['retention_proven']
        assert data == (payload if expected[1] == 'captured' else None)
        return proc.stdout


if __name__ == '__main__':
    absent = check(None, ('not_found', 'skipped', 'empty'))
    check(None, ('not_found', 'skipped', 'other'), 'other')
    check(b'abc', ('denied', 'skipped', 'target'), 'denied')
    check(b'abc', ('present', 'not_found', 'empty'), 'race')
    check(b'abc', ('present', 'captured', 'empty'), 'after')
    check(b'abc', ('present', 'captured', 'denied'), 'listing')
    good = check(bytes(range(256)) * 512, ('present', 'captured', 'target'), completed='1')
    check(None, 29, 'link')
    check(b'', 27)
    check(bytes(131073), 27)
    check(b'abc', 28, 'failed_encoder')
    for bad in (absent.replace(b'not_found', b'present'), good.replace(b'present', b'denied'),
                good.replace(b'listing=target', b'listing=target\nlisting=empty'), good[:-1]):
        try:
            v.parse(bad)
        except ValueError:
            continue
        raise AssertionError('inconsistent observation accepted')
    print('PASS separate lookup, open and listing; deletion races, binary limits, malformed reports')
