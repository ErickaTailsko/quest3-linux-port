"""QEMU-only, CPU-affine shared-data readers with receipt via virtual ECM."""
import argparse
import json
import os
import re
from pathlib import Path

import attributes
import exec_check
import receipt
import run
import views


def progress(data, overlap):
    marker = re.search(rb'^vm-overlap: verified=65536 advanced=6 minimum=([1-9][0-9]{0,7})\n', data, re.M)
    limit = next(size for name, _, size in views.bounds.FILES if name == 'Image')
    if data.count(b'vm-overlap:') != int(overlap) or (overlap and
            (not marker or marker.end() > data.find(b'vm-reader: ') or int(marker[1]) >= limit)):
        raise ValueError('missing or inconsistent ECM overlap evidence')
    return int(marker[1]) if overlap else 0


def verify(data, diagnostic=None, overlap=False):
    progress(data, overlap)
    hashes = views.verify(data, diagnostic)
    lines = [line.split(b'vm-reader: ', 1)[1] for line in data.splitlines() if b'vm-reader: ' in line]
    expected = [f'cpu={cpu} {digest}  /tmp/{name}.view'.encode()
                for cpu in range(6) for name, digest in hashes.items()]
    if lines != expected or b'SMP: Total of 6 processors activated' not in data:
        raise ValueError('unexpected CPU coverage or digest')
    return len(lines)


def experiment(out, combined=False, diagnostic=None, overlap=False):
    run.verify_config()
    out.mkdir(mode=0o700)
    archive = run.prepare(out, views=True, attributes=True, readers=True, exec_check=combined,
                          diagnostic=diagnostic, overlap=overlap)
    serial = run.run(out, archive, mte='off', cpus=6)
    report = run.verify(serial)
    data = receipt.decode(serial, report, run.RELEASE)
    (out / 'received.log').write_bytes(data)
    if combined:
        report.update(exec_steps=exec_check.verify(data),
                      markers=[run.digest(out / name) for name in ('marker-a', 'marker-b')])
    if diagnostic is not None:
        report.update(diagnostic_bytes=len(diagnostic), diagnostic_sha256=run.digest(out / 'diagnostic.gz'),
                      module_loading_tested=False, hardware_candidate=False)
    report.update(reader_digests=verify(data, diagnostic, overlap), attributes=attributes.verify(data, 'off'),
                  ecm_sample_bytes=65536 if overlap else 0,
                  minimum_reader_progress=progress(data, overlap),
                  image_sha256=run.digest(run.IMAGE), initrd_sha256=run.digest(archive),
                  serial_sha256=run.digest(out / 'serial.log'), dma_exclusion_proven=False,
                  secondary_shutdown_proven=False)
    (out / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--combined', action='store_true', help='also verify cross-CPU exec in this boot')
    os.umask(0o077)
    args = parser.parse_args()
    print(json.dumps(experiment(args.out.resolve(), args.combined)))
