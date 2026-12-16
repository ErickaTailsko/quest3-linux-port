#!/usr/bin/env python3
"""Fixed stock import/protection policy, with a separate module identity."""
import importlib.util
from pathlib import Path

repo = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    'trim5fit_artifact_checks', repo / 'tools/verify-cma-small-module.py')
checks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checks)
checks.NAME = 'q3_cma_trim5fit'
verify = checks.verify
