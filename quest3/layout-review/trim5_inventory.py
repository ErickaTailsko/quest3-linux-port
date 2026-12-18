"""Compare archived DT06 declarations only. Emit counts, never addresses."""
import hashlib
import json
from pathlib import Path

import fdtcheck


def review(before, after):
    if before.keys() != after.keys():
        raise ValueError('node set changed')
    cpus = [k for k, v in before.items() if v.get('device_type') == b'cpu\0']
    if len(cpus) != 6 or any(before[k].get('enable-method') != b'psci\0' for k in cpus):
        raise ValueError('unexpected CPU topology')
    ramoops = [k for k, v in before.items() if b'ramoops' in v.get('compatible', b'').split(b'\0')]
    if len(ramoops) != 1 or any(before[k] != after[k] for k in before
                               if k in ramoops or k in cpus or k == '/cpus' or k.startswith('/cpus/')):
        raise ValueError('changed CPU or ramoops declarations')
    keys = ('iommus', 'iommu-map', 'dmas', 'dma-coherent', 'memory-region')
    disabled = []
    for path, props in before.items():
        if any(props.get(k) != after[path].get(k) for k in keys):
            raise ValueError('changed DMA property')
        if props.get('status') != after[path].get('status'):
            disabled.append(path)
    if len(disabled) != 1:
        raise ValueError('unexpected number of status changes')
    node = disabled[0]
    if (before[node].get('compatible') != b'qcom,ucsi-glink\0' or 'status' in before[node]
            or after[node]['status'] != b'disabled\0'
            or any(set(keys).intersection(v) for k, v in before.items()
                   if k == node or k.startswith(node + '/'))):
        raise ValueError('unexpected status change')
    return dict(psci_cpus=len(cpus), ramoops_nodes=len(ramoops),
                declarations={k: sum(k in v for v in before.values()) for k in keys},
                runtime_verified=False, dma_exclusion_proven=False)


def archived_trees():
    private = Path(__file__).resolve().parents[2] / 'private-diagnostics'
    capture = private / 'buddy-imagefit-dtb-capture-06'
    raw = (capture / 'live.dtb').read_bytes()
    manifest = json.loads((capture / 'artifact-manifest.json').read_text())
    if hashlib.sha256(raw).hexdigest() != manifest['files']['live.dtb']['sha256']:
        raise ValueError('changed archived DT06')
    template = (private / 'trim5-retain-build-01/src/trim5-retain-trial/template.bin').read_bytes()
    if hashlib.sha256(template).hexdigest() != 'b6aaa9f1bb7827ace33f513130162590aaa9a79b70c10557999f173d4c48ba69':
        raise ValueError('unexpected prepared template')
    return fdtcheck.read(raw)[0], fdtcheck.read(template)[0]


if __name__ == '__main__':
    print(json.dumps(review(*archived_trees())))
