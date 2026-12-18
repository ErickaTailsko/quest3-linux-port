"""Offline, data-only QEMU fixture. No module insertion or device access."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'layout-review'))
import trim5_watchdog_abi as abi

LIMIT = 2 << 20
NAMES = ('qcom_wdt_core', 'gh_virt_wdt')
RELEASE = abi.MAGIC.split()[0].decode()
METADATA = '''
loaded=$(/bin/busybox lsmod) || fail fixture-lsmod
for name in qcom_wdt_core gh_virt_wdt; do
    if printf '%s\\n' "$loaded" | grep -q "^$name "; then fail fixture-loaded; fi
    found=$(/bin/busybox modinfo -F name "$name") || fail fixture-name
    [ "$found" = "$name" ] || fail fixture-lookup
    magic=$(/bin/busybox modinfo -F vermagic "$name") || fail fixture-vermagic
    [ "$magic" = "@MAGIC@" ] || fail fixture-release
    needs=$(/bin/busybox modinfo -F depends "$name") || fail fixture-depends
    case "$name:$needs" in
        qcom_wdt_core:|gh_virt_wdt:qcom_wdt_core) ;;
        *) fail fixture-provider ;;
    esac
done
log "VM module metadata names=2 versions=2 dependencies=1 loaded=0"
'''.replace('@MAGIC@', abi.MAGIC.decode())
METADATA_MARKER = b'q3-ram: VM module metadata names=2 versions=2 dependencies=1 loaded=0\n'
PROBE = '''
for name in qcom_wdt_core gh_virt_wdt; do
    file=/vm-fixtures/$name.bin
    [ -f "$file" ] && [ ! -L "$file" ] || fail fixture-file
    [ ! -e "/sys/module/$name" ] || fail fixture-active
    digest=$(/bin/busybox sha256sum "$file") || fail fixture-digest
    log "VM fixture $name sha256=${digest%% *}"
done
[ ! -e /vm-fixtures/qcom_soc_wdt.bin ] || fail fixture-unexpected
'''


def inputs():
    manifest = json.loads((abi.OUT.parent / 'manifest.json').read_text())
    report = abi.audit()['modules']
    if report['gh_virt_wdt']['enabled_dt_nodes'] != 1 or report['qcom_soc_wdt']['enabled_dt_nodes']:
        raise ValueError('unexpected DT driver coverage')
    result = {}
    for stem in abi.MODULES:
        name = Path(stem).name
        if name not in NAMES:
            continue
        path = abi.OUT / (stem + '.ko')
        result[name] = abi.checked(path, manifest[str(path.relative_to(abi.OUT.parent))])
    if tuple(result) != NAMES:
        raise ValueError('unexpected fixture set')
    return result


def package(out, baseline, metadata=False):
    files = inputs()
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        folder = Path(tmp) / 'vm-fixtures'
        folder.mkdir()
        for name, data in files.items():
            file = folder / (name + '.bin')
            file.write_bytes(data)
            file.chmod(0o400)
            os.utime(file, (0, 0))
        folder.chmod(0o700)
        os.utime(folder, (0, 0))
        entries = ['vm-fixtures', *(f'vm-fixtures/{name}.bin' for name in NAMES)]
        if metadata:
            from watchdog_dependencies import index, verify as verify_index
            result = index(files)
            verify_index(*result)
            directory = folder / RELEASE
            directory.mkdir(mode=0o700)
            dep = directory / 'modules.dep'
            # Map the audited two-file index to read-only fixture paths.
            lines = result[0]
            for name in NAMES:
                lines = [line.replace(name + '.ko', '/vm-fixtures/' + name + '.bin') for line in lines]
            dep.write_text('\n'.join(lines) + '\n')
            dep.chmod(0o400)
            for entry in (dep, directory, folder):
                os.utime(entry, (0, 0))
            entries.extend([f'vm-fixtures/{RELEASE}', f'vm-fixtures/{RELEASE}/modules.dep'])
        overlay = subprocess.check_output(
            ['cpio', '--quiet', '-o', '-H', 'newc', '--owner=0:0', '--reproducible'],
            cwd=tmp, input=('\n'.join(entries) + '\n').encode())
    packed = gzip.compress(gzip.decompress(baseline.read_bytes()) + overlay, mtime=0)
    if len(packed) > LIMIT:
        raise ValueError('diagnostic archive exceeds 2 MiB')
    path = out / 'vm-watchdog-fixtures.cpio.gz'
    with path.open('xb') as f:
        f.write(packed)
    return path, {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}


def verify(console, hashes, metadata=False):
    start = b'q3-ram: VM watchdog class=1 virtual=1 parent=0 attrs=0\n'
    end = b'q3-ram: FAILED: DT-role'
    expected = [f'q3-ram: VM fixture {name} sha256={hashes[name]}\n'.encode() for name in NAMES]
    markers = [start, *expected, *([METADATA_MARKER] if metadata else []), end]
    positions = [console.find(m) for m in markers]
    if (console.count(b'q3-ram: VM fixture ') != len(NAMES)
            or console.count(b'q3-ram: VM module metadata ') != int(metadata)
            or any(console.count(m) != 1 for m in markers)
            or positions != sorted(positions)):
        raise ValueError('incorrect or incomplete VM fixture evidence')
