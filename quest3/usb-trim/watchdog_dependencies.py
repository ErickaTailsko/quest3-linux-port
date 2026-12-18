"""Offline comparison of archived Android observations and trim5 module indexes."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import watchdog_fixture as fixture

abi = fixture.abi
CORE, GUEST = fixture.NAMES
SOC = 'qcom_soc_wdt'
RELEASE = abi.MAGIC.split()[0].decode()


def archive():
    folder = abi.ROOT / 'private-diagnostics/2026-11-16/eris-quest3-live-20261116-02'

    def read(manifest, name, command):
        row = json.loads((folder / manifest).read_text())['records'][name]
        if row['returncode'] != 0 or row['command'].strip() != command:
            raise ValueError('unexpected archived observation')
        return abi.checked(folder / name, row['sha256']).decode()

    driver = read('manifest.json', 'watchdog-driver.txt',
                  'readlink /sys/bus/platform/devices/hypervisor:qcom,gh-watchdog/driver')
    if driver.strip() != '../../../../bus/platform/drivers/gh-watchdog':
        raise ValueError('unconfirmed historical driver')
    text = read('additional-manifest.json', 'modules.txt', 'cat /proc/modules')
    wanted = {CORE, GUEST, SOC}
    rows = {}
    for row in map(str.split, text.splitlines()):
        if row and row[0] in wanted:
            if len(row) < 5 or row[4] != 'Live' or row[0] in rows:
                raise ValueError('ambiguous module state')
            rows[row[0]] = set(row[3].split(','))
    if rows.keys() != wanted or not {GUEST, SOC} <= rows[CORE]:
        raise ValueError('incomplete historical references')
    return dict(date='2026-11-16', platform_driver='gh-watchdog', live=sorted(rows),
                core_users_confirmed=2, simultaneous_snapshot_proven=False,
                current_state_verified=False, timer_running_verified=False)


def index(files):
    with tempfile.TemporaryDirectory(dir='/tmp/opencode') as tmp:
        root = Path(tmp)
        folder = root / 'lib/modules' / RELEASE
        folder.mkdir(parents=True)
        config = root / 'empty.conf'
        config.touch()
        for name, data in files.items():
            if name not in fixture.NAMES:
                raise ValueError('unexpected module')
            (folder / (name + '.ko')).write_bytes(data)
        (folder / 'modules.order').write_text(''.join(f'{name}.ko\n' for name in files))
        for name in ('modules.builtin', 'modules.builtin.modinfo'):
            shutil.copyfile(abi.BUILD / name, folder / name)
        proc = subprocess.run(['/usr/bin/depmod', '-C', config, '-b', root, '-m', '/lib/modules',
                               '-e', '-E', abi.BUILD / 'vmlinux.symvers', RELEASE],
                              env=dict(os.environ, LC_ALL='C'), capture_output=True,
                              text=True, check=True, timeout=15)
        deps = (folder / 'modules.dep').read_text().splitlines()
        aliases = [s for s in (folder / 'modules.alias').read_text().splitlines()
                   if s.strip() and not s.startswith('#')]
        return deps, aliases, proc.stdout, proc.stderr


def verify(deps, aliases, stdout, stderr):
    expected = [f'{CORE}.ko:', f'{GUEST}.ko: {CORE}.ko']
    if stdout or stderr or aliases or sorted(deps) != sorted(expected):
        raise ValueError('unexpected dependency index or diagnostics')


def audit():
    history = archive()
    files = fixture.inputs()
    verify(*index(files))
    negative = index({GUEST: files[GUEST]})
    try:
        verify(*negative)
    except ValueError:
        pass
    else:
        raise ValueError('incomplete package accepted')
    messages = negative[-1].splitlines()
    symbols = {m[1] for line in messages
               if (m := re.fullmatch(r'.*/gh_virt_wdt\.ko needs unknown symbol (\w+)', line))}
    exports = {line.split()[1] for line in (abi.OUT / 'modules-only.symvers').read_text().splitlines()}
    if len(messages) != 4 or len(symbols) != 4 or not symbols <= exports:
        raise ValueError('unexpected missing-core control')
    return dict(android_archive=history, trim5_index_verified=True, of_aliases=0,
                missing_core_unresolved=len(symbols), module_loading_tested=False)


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
