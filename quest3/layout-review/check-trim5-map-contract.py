"""Compile-only host review using the local protected build seed. No module link."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[2]
LLVM = ROOT / '.work/clang-prebuilts/clang-r450784e/bin'
SOURCE = Path(__file__).with_name('trim5-map-contract.c')


def check_config(out):
    stock = (ROOT / 'quest3/configs/stock-device.config').read_bytes()
    if hashlib.sha256(stock).hexdigest() != 'fa0342f1b1dc12d2a723ecb1e390877b31f729480ad8328a89c1b5ae6b1f9a99':
        raise ValueError('unexpected stock configuration')
    prepared = (out / '.config').read_text()
    keys = ('ARM64_4K_PAGES ARM64_MTE KFENCE RODATA_FULL_DEFAULT_ENABLED '
            'ARM64_VA_BITS ARM64_PA_BITS DEBUG_PAGEALLOC KASAN CFI_CLANG '
            'SHADOW_CALL_STACK LTO_CLANG_FULL MODVERSIONS ARM64_BTI_KERNEL ARM64_PTR_AUTH')
    for key in keys.split():
        pattern = rf'^(?:# )?CONFIG_{key}(?:=| ).*$'
        expected = re.findall(pattern, stock.decode(), re.M)
        if len(expected) != 1 or re.findall(pattern, prepared, re.M) != expected:
            raise ValueError('profile mismatch: ' + key)


def compile_ir(out, name, text):
    src = out.parent / name
    src.mkdir()
    (src / 'Makefile').write_text('obj-y := contract.o\n')
    (src / 'contract.c').write_text(text)
    subprocess.run(['tools/q3make', '-s', 'M=' + str(src), 'contract.o'], cwd=ROOT,
                   env=dict(os.environ, Q3_OUT=str(out)), check=True)
    ir = subprocess.check_output([LLVM / 'llvm-dis', src / 'contract.o', '-o', '-'], text=True)
    body = re.search(r'^define internal void @trim5_map_contract\(\).*?\n(.*?)^}', ir, re.M | re.S)
    if not body:
        raise ValueError('lost contract function')
    return [line.strip().split(', !dbg')[0] for line in body[1].splitlines()
            if line.strip() and '@llvm.dbg.' not in line]


def main():
    text = SOURCE.read_text()
    marker = '!= PTE_ATTRINDX(MT_NORMAL_TAGGED)'
    if text.count(marker) != 1:
        raise ValueError('missing control site')
    with tempfile.TemporaryDirectory(dir=ROOT / '.work') as tmp:
        out = Path(tmp) / 'out'
        shutil.copytree(ROOT / '.work/trim5-retain-stock-01', out, symlinks=True)
        check_config(out)
        if compile_ir(out, 'positive', text) != ['ret void']:
            raise ValueError('unresolved mapping contract')
        negative = compile_ir(out, 'negative', text.replace(marker, '!= PTE_ATTRINDX(MT_NORMAL)'))
        if not any('@__compiletime_assert_' in line for line in negative):
            raise ValueError('wrong attribute index went undetected')
    print(json.dumps(dict(config_keys=14, header_contract=True, negative_detected=True,
                          runtime_attributes_verified=False, cache_publication_proven=False)))


if __name__ == '__main__':
    main()
