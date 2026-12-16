#!/usr/bin/env python3
"""Actual trim4fit C bodies against existing mock/UBSan fixtures, no device."""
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
source = (here / 'q3_cma_trim4fit.c').read_text()
body = source[source.index('struct fit_record {'):source.index('module_init(')]
assert '#define REQUEST_PAGES 7168U' in source and '#define BASE_ALIGN_ORDER 9U' in source
assert '#define REQUEST_BYTES 29360128ULL' in source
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
    'q3_trim4fit_init', 'q3_trim4fit_exit', 'BASE_ALIGN_BYTES', 'static_assert'}
assert set(re.findall(r'\b([A-Za-z_]\w*)\s*\(', re.sub(r'/\*.*?\*/', '', body, flags=re.S))) <= allowed
harness = fixtures['harness'].replace('"q3_cma_small"', '"q3_cma_trim4fit"').replace(
    'count==512', 'count==7168')
harness += '\n#define PAGE_SIZE (1UL << PAGE_SHIFT)\n#define static_assert _Static_assert\n'
tests = fixtures['tests'].replace('small_record', 'fit_record').replace(
    'q3_small_', 'q3_trim4fit_').replace('SMALL_BYTES', 'REQUEST_BYTES')
marker = '    const u64 invalid[]='
assert marker in tests
tests = tests.replace(marker, '''    assert(REQUEST_PAGES==7168 && REQUEST_BYTES==29360128ULL);
    for(unsigned i=0;i<3;i++){
        reset();allocated_page.pa=rmem.base+i*BASE_ALIGN_BYTES;
        assert(!q3_trim4fit_init() && record.range_valid && record.release_ok);
        assert(allocs==1 && releases==1);assert(!normal_unload());
    }
    reset();allocated_page.pa=rmem.base+3*BASE_ALIGN_BYTES;
    assert(!q3_trim4fit_init() && !record.range_valid && record.error==-ERANGE && record.release_ok);
    assert(!normal_unload());
    const u64 invalid[]=''')
tests = tests.replace('PASS actual small-allocation C bodies:', 'PASS actual trim4fit C bodies (7168 pages, three aligned positions and upper bound):')
root = repo / 'private-diagnostics/host-test-tmp'
root.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(prefix='cma-trim4fit-', dir=root) as temporary:
    p = Path(temporary)
    (p / 'test.c').write_text(harness + body + tests)
    subprocess.run([os.environ.get('CC', 'cc'), '-std=gnu11', '-Wall', '-Wextra', '-Werror',
                    '-fsanitize=undefined', '-fno-sanitize-recover=all',
                    str(p / 'test.c'), '-o', str(p / 'test')], check=True, timeout=60)
    subprocess.run([str(p / 'test')], check=True, timeout=10)
