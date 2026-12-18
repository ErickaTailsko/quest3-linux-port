"""Offline page coverage and six-reader QEMU test of the archived diagnostic."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import readers
import run
from views import bounds

PROFILES = {
    'files': ('trim5-watchdog-files-01', 785433, 192,
              'ab9a52b608de32a8233027c79db9d81bbdc8545df327f10c212838b50513fb19'),
    'metadata': ('trim5-watchdog-metadata-vm-01', 775010, 190,
                 'a90c42feaa43937a371ea1bcae27dbfe277b6b3a7b3d045425e50f9776946fb9'),
    'devpts': ('trim5-busybox-devpts-01', 578382, 142,
               '8618395a635d07915179fb731902e028eeb6f48cfcacc62732d51d187b757501'),
}


def layout(size, exclusive, pages):
    if (type(size) is not int or type(exclusive) is not int or type(pages) is not int
            or not 0 < size <= 2 << 20 or exclusive != size
            or pages != (size + bounds.PAGE - 1) // bounds.PAGE):
        raise ValueError('invalid archive size, exclusive offset or page count')
    span = pages * bounds.PAGE
    lines = (64, 128, 256, 512, 1024, 2048)
    check = bounds.cache_page_envelope.review(0, span, 0, span, 64, bounds.PAGE, effect_lines=lines)
    if check['domain_status'] != 'PASS' or check['step_interval'] != [0, span]:
        raise ValueError('conditional page envelope failed')
    other = sum((occupied + bounds.PAGE - 1) // bounds.PAGE
                for name, _, occupied in bounds.FILES if name != 'initrd')
    return dict(archive_bytes=size, pages=pages, zero_tail=span-size, total_pages=other+pages,
                total_span_bytes=(other+pages)*bounds.PAGE, unused_initrd_pages=512-pages,
                file_only_missed=span-((size+63)//64)*64, line_hypotheses=lines,
                physical_allocations_verified=False, cache_publication_proven=False)


def reviewed_input(folder, profile):
    _, exclusive, pages, sha = PROFILES[profile]
    if profile == 'devpts':
        binary = folder / 'work/busybox-arm64'
        if run.digest(binary) != 'd7be02117ce15712d76845edbc75f96ddcb3dc1fbeeeecdb0541674d1377372e':
            raise ValueError('unexpected Unix98 BusyBox')
        with tempfile.TemporaryDirectory(dir='/tmp/opencode') as tmp:
            archive = Path(tmp) / 'devpts.cpio.gz'
            subprocess.run([sys.executable, run.SOURCE / 'build.py', '--busybox', binary,
                            '--out', archive], check=True, timeout=30, stdout=subprocess.DEVNULL)
            data = archive.read_bytes()
        return checked_archive(data, profile)
    source = folder / 'vm-watchdog-fixtures.cpio.gz'
    manifest = json.loads((folder / 'manifest.json').read_text())
    raw = (folder / 'result.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != manifest['result.json'] or manifest[source.name] != sha:
        raise ValueError('changed diagnostic evidence')
    record = json.loads(raw)
    if (record['initrd_sha256'] != sha or record['initrd_bytes'] != exclusive
            or record['module_loading_tested'] is not False or record['hardware_candidate'] is not False
            or record['fixture_readbacks'] != 4 or record['guest_pstore_check_passed'] is not True
            or record.get('metadata_boots', 0) != (2 if profile == 'metadata' else 0)):
        raise ValueError('wrong diagnostic profile')
    return checked_archive(source.read_bytes(), profile)


def checked_archive(data, profile):
    _, exclusive, pages, sha = PROFILES[profile]
    if hashlib.sha256(data).hexdigest() != sha:
        raise ValueError('unexpected diagnostic archive')
    report = layout(len(data), exclusive, pages)
    if profile == 'devpts':
        padded = hashlib.sha256(data + bytes(report['zero_tail'])).hexdigest()
        if padded != 'c371b6cdb8c756a16eeb626666346c5c6999225cded3fd958dbf844bb5f961e7':
            raise ValueError('unexpected Unix98 extent')
        report.update(padded_sha256=padded)
    report.update(profile=profile, archive_sha256=sha)
    return data, report


def main(out, profile, overlap=False):
    folder = run.ROOT / 'private-diagnostics' / PROFILES[profile][0]
    data, report = reviewed_input(folder, profile)
    result = readers.experiment(out, combined=True, diagnostic=data, overlap=overlap)
    if (result['diagnostic_sha256'] != report['archive_sha256']
            or result['diagnostic_bytes'] != len(data) or result['reader_digests'] != 18):
        raise ValueError('incorrect guest inputs or readbacks')
    (out / 'layout.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--profile', choices=PROFILES, default='files')
    parser.add_argument('--overlap', action='store_true', help='verify ECM traffic before readers exit')
    os.umask(0o077)
    args = parser.parse_args()
    main(args.out.resolve(), args.profile, args.overlap)
