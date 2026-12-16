#!/usr/bin/env python3
"""Same fixed import/protection policy as small CMA, separate module identity."""
import importlib.util
from pathlib import Path

repo = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    'imagefit_artifact_checks', repo / 'tools/verify-cma-small-module.py')
checks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checks)
checks.NAME = 'q3_cma_imagefit'
verify = checks.verify

if __name__ == '__main__':
    import argparse
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('module', 'out', 'source', 'symvers', 'stock-config'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.module, args.out, args.source,
                            args.symvers, args.stock_config), indent=2))
