#!/usr/bin/env python3
"""Synthetic ELF/provenance negatives for the exact diagnostic import policy."""
from pathlib import Path

here = Path(__file__).resolve().parent
repo = here.parents[1]
original = repo / 'tools/test-cma-small-module.py'
text = original.read_text()
replacements = {
    "Path(__file__).with_name('verify-cma-small-module.py')": repr(str(here / 'verify-module.py')),
    'spec.loader.exec_module(m)': 'spec.loader.exec_module(m)\nm = m.checks',
    'name=q3_cma_small': 'name=q3_cma_diag',
    '[0x94000000] * 4': '[0x94000000] * 6',
    "(16, 'cma_release', 283), (20, 'module_put', 283)]":
        "(16, 'cma_release', 283), (20, 'module_put', 283),\n"
        "             (24, 'try_module_get', 283), (28, 'module_put', 283)]",
    'PASS small-CMA artifact checks:': 'PASS diagnostic artifact checks:',
}
for before, after in replacements.items():
    assert before in text, before
    text = text.replace(before, after)
exec(compile(text, str(original) + ':diagnostic-fixture', 'exec'),
     {'__file__': str(original), '__name__': '__main__'})
