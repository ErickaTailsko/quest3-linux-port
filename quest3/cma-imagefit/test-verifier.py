#!/usr/bin/env python3
"""Reuse synthetic ELF negatives under the separate imagefit module identity."""
from pathlib import Path

here = Path(__file__).resolve().parent
repo = here.parents[1]
original = repo / 'tools/test-cma-small-module.py'
text = original.read_text()
before = "Path(__file__).with_name('verify-cma-small-module.py')"
assert before in text
text = text.replace(before, repr(str(here / 'verify-module.py')))
text = text.replace('spec.loader.exec_module(m)', 'spec.loader.exec_module(m)\nm = m.checks')
text = text.replace('name=q3_cma_small', 'name=q3_cma_imagefit')
text = text.replace('PASS small-CMA artifact checks:', 'PASS imagefit artifact checks:')
# Keep the fixture's tools-relative temporary directory resolution intact.
namespace = {'__file__': str(original), '__name__': '__main__'}
exec(compile(text, str(original) + ':imagefit-fixture', 'exec'), namespace)
