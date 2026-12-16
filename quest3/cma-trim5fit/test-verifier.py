#!/usr/bin/env python3
"""Synthetic artifact negatives against the separate trim5fit identity."""
from pathlib import Path

here = Path(__file__).resolve().parent
original = here.parent / 'cma-imagefit/test-verifier.py'
text = original.read_text().replace('q3_cma_imagefit', 'q3_cma_trim5fit')
text = text.replace('PASS imagefit artifact checks:', 'PASS trim5fit artifact checks:')
exec(compile(text, str(original) + ':trim5fit-fixture', 'exec'),
     {'__file__': str(here / 'test-verifier.py'), '__name__': '__main__'})
