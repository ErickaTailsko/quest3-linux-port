#!/usr/bin/env python3
"""Synthetic artifact negatives against the separate trim4fit identity."""
from pathlib import Path

here = Path(__file__).resolve().parent
original = here.parent / 'cma-imagefit/test-verifier.py'
text = original.read_text().replace('q3_cma_imagefit', 'q3_cma_trim4fit')
text = text.replace('PASS imagefit artifact checks:', 'PASS trim4fit artifact checks:')
exec(compile(text, str(original) + ':trim4fit-fixture', 'exec'),
     {'__file__': str(here / 'test-verifier.py'), '__name__': '__main__'})
