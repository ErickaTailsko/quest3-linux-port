"""Independent host oracle for synthetic trim5 spans in the VM."""
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'layout-review'))
import trim5_cache_bounds as bounds


def expected():
    rows = {}
    for index, (name, size, occupied) in enumerate(bounds.FILES, 1):
        pages = (occupied + bounds.PAGE - 1) // bounds.PAGE
        digest = hashlib.sha256()
        for page in range(pages):
            pattern = (index << 24 | page).to_bytes(4, 'little') * (bounds.PAGE // 4)
            valid = max(0, size - page * bounds.PAGE)
            digest.update(pattern[:valid].ljust(bounds.PAGE, b'\0'))
        rows[name] = digest.hexdigest()
    return rows


def verify(payload, diagnostic=None):
    archive = [line.split(b'vm-archive: ', 1)[1] for line in payload.splitlines() if b'vm-archive: ' in line]
    raw = [] if diagnostic is None else [
        f'bytes={len(diagnostic)}'.encode(), f'sha256={hashlib.sha256(diagnostic).hexdigest()}'.encode()]
    if archive != raw:
        raise ValueError('incorrect archive length or unpadded digest')
    lines = [line.split(b'vm-view: ', 1)[1] for line in payload.splitlines() if b'vm-view: ' in line]
    wanted = expected()
    if diagnostic is not None:
        padding = bytes(-len(diagnostic) % bounds.PAGE)
        wanted['initrd'] = hashlib.sha256(diagnostic + padding).hexdigest()
    if lines != [f'{key} {value}'.encode() for key, value in wanted.items()]:
        raise ValueError('missing or incorrect virtual span digest')
    return wanted
