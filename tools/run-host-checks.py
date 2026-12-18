#!/usr/bin/env python3
"""Run host-only regression models; no real ADB or kernel module operations."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

repo = Path(__file__).resolve().parents[1]
q = repo / 'quest3'
ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('--report', type=Path, default=repo / 'test-results.json')
args = ap.parse_args()
tests = [
    '../tools/test-startup-timeline.py',
    '../tools/test-qmp-candidate.py',
    '../tools/test-usb-trim4.py',
    '../tools/test-usb-trim5.py',
    '../tools/test-cma-identity-module.py',
    '../tools/test-cma-small-module.py',
    '../tools/test-handoff-exports.py',
    '../tools/test-memory-window.py',
    '../tools/test-memory-survey.py',
    '../tools/test-section-coverage.py',
    '../tools/test-stock-allocation.py',
    '../tools/test-memory-map-collector.py',
    '../tools/test-payload-geometry.py',
    'memory-window-probe/test-probe.py',
    'pageblock-stop-snapshot/test-callback.py',
    'pageblock-stop-snapshot/test-controller.py',
    'reserved-descriptor-query/test-query.py',
    'reserved-descriptor-query/test-controller.py',
    'cma-identity-query/test-query.py',
    'cma-small-allocation/test-small.py',
    'cma-small-allocation/test-runner.py',
    'cma-imagefit/test-source.py',
    'cma-imagefit/test-runner.py',
    'cma-imagefit/test-verifier.py',
    'cma-imagefit/test-geometry.py',
    'cma-trim4fit/test-source.py',
    'cma-trim4fit/test-runner.py',
    'cma-trim4fit/test-verifier.py',
    'cma-trim5fit/test-source.py',
    'cma-trim5fit/test-runner.py',
    'cma-trim5fit/test-verifier.py',
    'trim5-joint-fit/test-joint.py',
    'trim5-joint-fit/test-runner.py',
    'trim5-joint-fit/test-integration.py',
    'trim5-staging/test-stage.py',
    'trim5-stream/test-stream.py',
    'trim5-map-trial/test-trial.py',
    'trim5-pattern-trial/test-pattern.py',
    'trim5-pattern-trial/test-runner.py',
    'trim5-stage-trial/test-stage.py',
    'trim5-stage-trial/test-runner.py',
    'trim5-stage-trial/test-integration.py',
    'trim5-retain-trial/test-stage.py',
    'trim5-retain-trial/test-runner.py',
    'trim5-retain-trial/test-integration.py',
    'layout-review/test-trim5-cache-bounds.py',
    'layout-review/test-trim5-dependencies.py',
    'layout-review/test-trim5-cpu.py',
    'device-tools/test-domain-snapshot.py',
    'device-tools/test-group-members.py',
    'layout-review/test-watchdog-abi.py',
    'usb-trim/test-watchdog-dependencies.py',
    'pstore-capture/test-early-console.py',
    'pstore-capture/test-next-boot.py',
    'pstore-capture/test-console-visibility.py',
    'virt-ecm/test-serial.py',
    'virt-ecm/test-diagnostic-layout.py',
    'cma-diagnostic/test-classify.py',
    'cma-diagnostic/test-c-source.py',
    'cma-diagnostic/test-runner.py',
    'cma-diagnostic/test-verifier.py',
    'cma-diagnostic/test-cma-null-paths.py',
    'cma-consumer-review/test-review.py',
    'allocator-route-review/test-review.py',
    'contig-range-review/test-review.py',
    'contig-range-review/test-history.py',
    'buddy-imagefit/test-core.py',
    'buddy-imagefit-trial/test-trial.py',
    'buddy-imagefit-trial/test-runner.py',
    'buddy-imagefit-trial/test-runner-02.py',
    'dtb-chunk-capture/test-collector.py',
    '../tools/test-buddy-trial-module.py',
    'cma-identity-query/test-controller.py',
    'cma-identity-query/test-transport.py',
    'cma-identity-query/test-receipts.py',
    'cma-identity-query/native-supervisor/test-supervisor.py',
    'cma-identity-query/native-supervisor/test-android-verifier.py',
    'cma-identity-query/native-supervisor/test-v2-catalog.py',
    'cma-identity-query/native-supervisor/test-chain-v3.py',
    'cma-identity-query/native-supervisor/test-bootstrap.py',
    'cma-identity-query/native-supervisor/test-bootstrap-android-verifier.py',
    'cma-identity-query/native-supervisor/test-bootstrap-ack.py',
    'cma-identity-query/native-supervisor/test-bootstrap-completion.py',
    'cma-identity-query/native-supervisor/test-bootstrap-witness.py',
    'cma-identity-query/native-supervisor/test-witness-audit.py',
    'cma-identity-query/native-supervisor/test-witness-client-policy.py',
    'cma-identity-query/native-supervisor/test-witness-log-monitor.py',
    'cma-identity-query/native-supervisor/test-monitor-anchor-store.py',
    'layout-review/test-bootargs.py',
    'layout-review/test-returned-layout.py',
    'layout-review/test-returned-layout-core.py',
    'layout-review/test-relocation-plan.py',
    'layout-review/test-staging-comparison.py',
    'layout-review/test-direct-staging-trace.py',
    'layout-review/test-cache-publication-plan.py',
    'layout-review/test-staging-binding-review.py',
    'layout-review/test-cache-leaf-static-review.py',
    'layout-review/test-cache-leaf-import-review.py',
    'layout-review/test-cache-effect-envelope.py',
    'layout-review/test-cache-page-envelope.py',
    'layout-review/test-staging-page-binding.py',
    'layout-review/test-mapping-projection-review.py',
    'layout-review/test-staging-mapping-binding.py',
    'layout-review/test-mapping-temporal-review.py',
    'layout-review/test-staging-temporal-binding.py',
    'layout-review/test-dependency-retention-review.py',
    'layout-review/test-dependency-lifetime-review.py',
    'layout-review/test-staging-dependency-binding.py',
    'tests/collect-readonly-test.py', 'tests/cpu-flow-test.py',
    'tests/layout-host-test.py', 'tests/platform-host-test.py',
    'tests/preflight-dispatch-test.py', 'tests/scm-control-order-test.py',
    'tests/scm-host-test.py', 'usb-minimal/test-init.py',
    'usb-minimal/test-usb-role.py', 'handoff-observer/test.py',
    'cpu-hotplug-probe/test.py', 'cpu-multi-probe/test.py',
    'syscore-probe/test.py', 'restart-backend-design/phase_model.py',
    'restart-backend-design/test-memory-lifetime.py',
    'restart-backend-design/allocation_ownership_model.py',
    'restart-backend-design/test-cma-identity.py',
    'restart-backend-design/test-mem-buf-ranges.py',
    'ramoops-snapshot/test-copy.py', 'ramoops-snapshot/test-tools.py',
    'ramoops-snapshot/test-pmsg-stage.py', 'ramoops-snapshot/test-pmsg-compare.py',
    'warm-reset-guard/test-state.py', 'warm-reset-guard/test-cycle.py',
    'warm-reset-guard/test-request.py',
]
results = []
for name in tests:
    start = time.monotonic()
    completed = subprocess.run([sys.executable, str(q / name)], capture_output=True, text=True, timeout=120)
    results.append({'test': name, 'status': 'pass' if completed.returncode == 0 else 'fail',
                    'seconds': round(time.monotonic() - start, 3),
                    'stdout': completed.stdout, 'stderr': completed.stderr})
    print(results[-1]['status'].upper(), name, flush=True)
    if completed.returncode:
        print(completed.stderr or completed.stdout, flush=True)
llvm = os.environ.get('Q3_LLVM')
if not llvm:
    nm = shutil.which('llvm-nm')
    if nm and (Path(nm).parent / 'llvm-objdump').is_file():
        llvm = str(Path(nm).parent)
objdump = os.environ.get('Q3_OBJDUMP') or shutil.which('llvm-objdump')
for name, enabled in [('tests/x18-frame-test.py', bool(objdump)), ('verify-cfi-guards.py', bool(llvm))]:
    if not enabled:
        results.append({'test': name, 'status': 'skip', 'reason': 'external LLVM not configured'})
        print('SKIP', name)
        continue
    env = os.environ.copy()
    if llvm:
        env['Q3_LLVM'] = llvm
    if objdump:
        env['Q3_OBJDUMP'] = objdump
    completed = subprocess.run([sys.executable, str(q / name)], env=env,
                               capture_output=True, text=True, timeout=120)
    results.append({'test': name, 'status': 'pass' if completed.returncode == 0 else 'fail',
                    'stdout': completed.stdout, 'stderr': completed.stderr})
    print(results[-1]['status'].upper(), name, flush=True)
    if completed.returncode:
        print(completed.stderr or completed.stdout)
report = {'scope': 'host models/compiled source checks only; no hardware or boot validation',
          'passed': sum(r['status'] == 'pass' for r in results),
          'failed': sum(r['status'] == 'fail' for r in results),
          'skipped': sum(r['status'] == 'skip' for r in results), 'results': results}
args.report.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({key: report[key] for key in ('passed', 'failed', 'skipped')}))
raise SystemExit(1 if report['failed'] else 0)
