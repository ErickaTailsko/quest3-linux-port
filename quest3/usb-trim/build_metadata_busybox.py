"""Build isolated ARM64 BusyBox inspection or Unix98 PTY variants."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

SOURCE = Path(__file__).resolve().parents[1] / 'usb-minimal'
TARBALL = 'busybox-1.36.1.tar.bz2'
EXPECTED = {TARBALL: 'b8cc24c9574d809e7279c3be349795c5d5ceb6fdf19ca709f80cde50e47de314',
            'busybox.config': '8b44e306981b893df5d8f231ab3a99095457903e2d94f25b23c2ae0ab5430e3d',
            'busybox-arm64': '7a6bb12f290c7b74f270a819594a90b4206c675cf47e4439ebc91f78f0d96076'}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def applets(path):
    data = subprocess.check_output(['qemu-aarch64', '-0', 'busybox', path, '--list'], timeout=10)
    return set(data.decode().splitlines())


def verify(path, devpts=False):
    original = SOURCE / 'busybox-arm64'
    if digest(original) != EXPECTED[original.name]:
        raise ValueError('unexpected baseline')
    baseline = applets(original)
    actual = applets(path)
    expected = baseline if devpts else baseline | {'lsmod', 'modinfo'}
    if (len(baseline) != 27 or actual != expected
            or actual & {'insmod', 'modprobe', 'rmmod'}):
        raise ValueError('unexpected BusyBox applets')
    if devpts and (b'/dev/ptmx' not in path.read_bytes() or b'/dev/ptyXX' in path.read_bytes()):
        raise ValueError('unexpected PTY paths')
    return dict(busybox_sha256=digest(path), applets=len(actual), added=sorted(actual-baseline))


def build(out, devpts=False):
    if any(digest(SOURCE / name) != sha for name, sha in EXPECTED.items()):
        raise ValueError('unexpected BusyBox sources')
    out.mkdir(mode=0o700)
    shutil.copyfile(SOURCE / TARBALL, out / TARBALL)
    shutil.copyfile(SOURCE / 'rebuild-busybox.sh', out / 'rebuild-busybox.sh')
    config = (SOURCE / 'busybox.config').read_text()
    # The baseline rebuild script selects the cross compiler's default sysroot.
    config = re.sub(r'^CONFIG_SYSROOT=.*$', 'CONFIG_SYSROOT=""', config, flags=re.M)
    if devpts:
        config = config.replace('# CONFIG_FEATURE_DEVPTS is not set', 'CONFIG_FEATURE_DEVPTS=y')
    else:
        for name in ('LSMOD', 'MODINFO'):
            config = config.replace(f'# CONFIG_{name} is not set', f'CONFIG_{name}=y')
        config = config.replace('CONFIG_DEFAULT_MODULES_DIR=""', 'CONFIG_DEFAULT_MODULES_DIR="/vm-fixtures"')
        config = config.replace('CONFIG_DEFAULT_DEPMOD_FILE=""', 'CONFIG_DEFAULT_DEPMOD_FILE="modules.dep"')
    (out / 'busybox.config').write_text(config)
    work = out / 'work'
    subprocess.run(['bash', out / 'rebuild-busybox.sh', work], check=True,
                   env=dict(os.environ, BUSYBOX_SYSROOT='', CROSS_COMPILE='aarch64-linux-gnu-',
                            LC_ALL='C', SOURCE_DATE_EPOCH='1704067200'))
    actual = (work / 'busybox-1.36.1/.config').read_text()
    settings = lambda text: {line for line in text.splitlines() if line.startswith(('CONFIG_', '# CONFIG_'))}
    if settings(actual) != settings(config):
        raise ValueError('unexpected configuration change')
    report = verify(work / 'busybox-arm64', devpts)
    (out / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--devpts-only', action='store_true', help='keep original applets, enable Unix98 PTYs')
    os.umask(0o077)
    args = parser.parse_args()
    print(json.dumps(build(args.out.resolve(), args.devpts_only)))
