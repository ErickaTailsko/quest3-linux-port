#!/usr/bin/env python3
"""Compile actual 8000-page C bodies with shared mock fixtures, never kernel/ADB."""
import ast
import os
from pathlib import Path
import re
import subprocess
import tempfile

here = Path(__file__).resolve().parent
repo = here.parents[1]
tree = ast.parse((here.parent / 'cma-small-allocation/test-small.py').read_text())
fixtures = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body
            if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
            and n.targets[0].id in ('harness', 'tests', 'allowed_calls')}
source = (here / 'q3_cma_imagefit.c').read_text()
body = source[source.index('struct fit_record {'):source.index('module_init(')]
assert '#define REQUEST_PAGES 8000U' in source and '#define BASE_ALIGN_ORDER 9U' in source
assert '#define REQUEST_BYTES 32768000ULL' in source
assert 'pa & (BASE_ALIGN_BYTES - 1)' in source and 'r->size - REQUEST_BYTES' in source
assert 'pa & (REQUEST_BYTES - 1)' not in source
assert source.count('= cma_alloc(') == source.count('= cma_release(') == 1
assert '__initdata' not in source and '__initconst' not in source
assert re.findall(r'^module_param(?:_string)?\((\w+)', source, re.M) == ['run_once', 'attempt']
for forbidden in ('__nocfi', 'kallsyms', 'kprobe', 'alloc_contig_range(', 'phys_to_virt(',
                  'alloc_pages(', 'ioremap(', 'memremap(', 'stop_machine(', 'schedule_work(',
                  'msleep(', 'memset(', '__GFP_ZERO', '__GFP_NOFAIL', 'area->', 'page_address('):
    assert forbidden not in source
allowed = (fixtures['allowed_calls'] - {'q3_small_init', 'q3_small_exit', 'SMALL_BYTES'}) | {
    'q3_imagefit_init', 'q3_imagefit_exit', 'BASE_ALIGN_BYTES', 'static_assert'}
assert set(re.findall(r'\b([A-Za-z_]\w*)\s*\(', re.sub(r'/\*.*?\*/', '', body, flags=re.S))) <= allowed
harness = fixtures['harness'].replace('"q3_cma_small"', '"q3_cma_imagefit"').replace(
    'count==512', 'count==8000')
harness += '\n#define PAGE_SIZE (1UL << PAGE_SHIFT)\n#define static_assert _Static_assert\n'
tests = fixtures['tests'].replace('small_record', 'fit_record').replace(
    'q3_small_', 'q3_imagefit_').replace('SMALL_BYTES', 'REQUEST_BYTES')
# The old 2 MiB test could place the request at the upper edge. Here that
# position is 768 KiB off the base, NOT 2 MiB aligned: it must be rejected.
old = '''reset();allocated_page.pa=rmem.base+rmem.size-REQUEST_BYTES;
    assert(!q3_imagefit_init() && record.range_valid && record.release_ok);assert(!normal_unload());'''
new = '''reset();allocated_page.pa=rmem.base+rmem.size-REQUEST_BYTES;
    assert(!q3_imagefit_init() && !record.range_valid && record.error==-ERANGE && record.release_ok);
    assert(!normal_unload());'''
assert old in tests
tests = tests.replace(old, new)
tests = tests.replace('int main(void) {', '''int main(void) {
    assert(REQUEST_BYTES == 32768000ULL && REQUEST_PAGES == 8000);
    assert(REQUEST_BYTES % BASE_ALIGN_BYTES != 0);
''')
marker = '    const u64 invalid[]='
assert marker in tests
tests = tests.replace(marker, '''    const u64 bases[]={0x40000000ULL,0x40400000ULL,0x40800000ULL,0xfe000000ULL};
    for(unsigned i=0;i<sizeof(bases)/sizeof(bases[0]);i++){
        reset();rmem.base=bases[i];allocated_page.pa=rmem.base;
        assert(!q3_imagefit_init() && record.range_valid && record.release_ok);
        assert(allocs==1 && releases==1 && !record.held);assert(!normal_unload());
    }
    reset();allocated_page.pa=rmem.base+BASE_ALIGN_BYTES;
    assert(!q3_imagefit_init() && !record.range_valid && record.error==-ERANGE && record.release_ok);
    assert(!normal_unload());
    const u64 invalid[]=''')
tests = tests.replace('PASS actual small-allocation C bodies:', 'PASS actual imagefit C bodies (8000 pages, non-power-of-two length, independent base alignment):')
root = repo / 'private-diagnostics/host-test-tmp'
root.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(prefix='cma-imagefit-', dir=root) as temporary:
    p = Path(temporary)
    (p / 'test.c').write_text(harness + body + tests)
    subprocess.run([os.environ.get('CC', 'cc'), '-std=gnu11', '-Wall', '-Wextra', '-Werror',
                    '-fsanitize=undefined', '-fno-sanitize-recover=all',
                    str(p / 'test.c'), '-o', str(p / 'test')], check=True, timeout=60)
    subprocess.run([str(p / 'test')], check=True, timeout=10)
