#!/usr/bin/env python3
"""Offline diagnostic artifact: fixed imports, protections, direct call counts."""
import importlib.util
from pathlib import Path

repo = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    'diagnostic_artifact_checks', repo / 'tools/verify-cma-small-module.py')
checks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checks)
checks.NAME = 'q3_cma_diag'
checks.IMPORTS = checks.IMPORTS | {
    'for_each_kernel_tracepoint', 'tracepoint_probe_register',
    'tracepoint_probe_unregister', 'tracepoint_srcu', 'synchronize_srcu',
    'synchronize_rcu',
}
checks.CALL_COUNTS = {'cma_alloc': 1, 'cma_release': 1, 'try_module_get': 2, 'module_put': 2}


def verify(module, out, source, symvers, stock_config):
    if (module.parent / 'observer.h').read_bytes() != (source.parent / 'observer.h').read_bytes():
        raise ValueError('observer header copy mismatch')
    result = checks.verify(module, out, source, symvers, stock_config)
    return dict(result, observer_header_sha256=checks.base.digest(
        (source.parent / 'observer.h').read_bytes()),
        fixed_call_counts=checks.CALL_COUNTS,
        allocator_refcount_direct_call_sites=checks.CALL_COUNTS)
