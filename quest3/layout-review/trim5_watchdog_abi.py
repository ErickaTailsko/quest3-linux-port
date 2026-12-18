"""Read-only review of private trim5 watchdog build artifacts, never a loader."""
import json
from pathlib import Path
import runpy
import struct
import subprocess

import trim5_inventory
from trim5_dependencies import available
from trim5_peripherals import ROOT, BUILD, checked

ELF = runpy.run_path(str(ROOT / 'tools/verify-cma-identity-module.py'))
NM = ROOT / '.work/clang-prebuilts/clang-r450784e/bin/llvm-nm'
OUT = ROOT / 'private-diagnostics/trim5-watchdog-build-01/out'
CORE = 'drivers/soc/qcom/qcom_wdt_core'
MODULES = {CORE: None, 'drivers/virt/gunyah/gh_virt_wdt': b'qcom,gh-watchdog',
           'drivers/soc/qcom/qcom_soc_wdt': b'qcom,msm-watchdog'}
MAGIC = b'5.10.246-gd7102a837402-q3-usb-trim5 SMP preempt mod_unload modversions aarch64'


def providers(kernel, modules):
    exports = {}
    for text, expected in ((kernel, 'vmlinux'), (modules, CORE)):
        for line in text.splitlines():
            crc, name, owner, kind, *extra = line.split()
            if (name in exports or owner != expected or not kind.startswith('EXPORT_SYMBOL')
                    or not 0 <= int(crc, 16) <= 0xffffffff):
                raise ValueError('unexpected symbol provider')
            exports[name] = (int(crc, 16), owner)
    return exports


def validate(records, imports, exports, driver):
    if not records or len(records) % 64:
        raise ValueError('invalid version section')
    used = set()
    core = set()
    for crc, raw in struct.iter_unpack('<Q56s', records):
        name = ELF['cstring'](raw, 0)
        if not name or name in used or name not in exports or exports[name][0] != crc:
            raise ValueError('duplicate, unresolved or mismatched version')
        used.add(name)
        if exports[name][1] == CORE:
            core.add(name)
    if used != imports | {'module_layout'} or (driver and 'qcom_wdt_register' not in core) or (not driver and core):
        raise ValueError('unexpected provider or import set')
    return dict(version_records=len(used), core_records=len(core), kernel_records=len(used-core))


def audit():
    for path, digest in (
        ('.config', '837d3180318f588ee6abb08dee4685ccc3c00d06403a44dbdbd4071f6121ecf0'),
        ('arch/arm64/boot/Image', 'eb451e39efe78901cbb6074e3f7e9c676ce167d0642189bd423daf75ff6d786f'),
        ('vmlinux.symvers', '71dc1265dcae97347c65cc3c6c5e801a99a7884fc097fb53a3d0b08a30f7f4b9'),
    ):
        checked(OUT / path, digest)
        checked(BUILD / path, digest)
    exports = providers((OUT / 'vmlinux.symvers').read_text(), (OUT / 'modules-only.symvers').read_text())
    trees = trim5_inventory.archived_trees()
    trim5_inventory.review(*trees)
    report = {}
    for stem, compatible in MODULES.items():
        path = OUT / (stem + '.ko')
        command = (path.parent / ('.' + path.stem + '.o.cmd')).read_text()
        ELF['check_command'](command, True)
        if '-mbranch-protection=pac-ret+leaf+bti' not in command.splitlines()[0].split():
            raise ValueError('missing PAC/BTI flags')
        blob = path.read_bytes()
        _, sections = ELF['elf_sections'](blob)
        info = sections['.modinfo'][1].split(b'\0')
        for key, value in ((b'name', path.stem.encode()), (b'vermagic', MAGIC),
                           (b'license', b'GPL v2'), (b'depends', b'qcom_wdt_core' if compatible else b'')):
            if [x for x in info if x.startswith(key + b'=')] != [key + b'=' + value]:
                raise ValueError('unexpected module metadata')
        symbols = subprocess.check_output([NM, '-u', path], text=True)
        imports = {line.split()[-1] for line in symbols.splitlines() if line.strip()}
        row = validate(sections['__versions'][1], imports, exports, bool(compatible))
        row['of_alias'] = any(x.startswith(b'alias=of:') for x in info)
        if compatible:
            if compatible + b'\0' not in blob:
                raise ValueError('missing compatibility string')
            counts = [sum(compatible in props.get('compatible', b'').split(b'\0') and available(tree, key)
                          for key, props in tree.items()) for tree in trees]
            if counts[0] != counts[1]:
                raise ValueError('changed DT coverage')
            row['enabled_dt_nodes'] = counts[0]
        report[path.stem] = row
    return dict(modules=report, runtime_binding_verified=False, watchdog_activity_verified=False)


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
