"""Offline sensitivity analysis. No addresses, hardware queries or cache operations."""
import json
from pathlib import Path

import cache_page_envelope

PAGE = 4096
# File bytes and minimum occupied bytes, in staging order.
FILES = (('Image', 22643200, 24248320), ('initrd', 595037, 595037),
         ('dtb', 698776, 698776))


def cwg_bound(fields):
    """Reduce synthetic raw CWG fields, checking reserved values BEFORE reduction."""
    if type(fields) is not tuple or not 1 <= len(fields) <= 32:
        raise ValueError('expected a bounded nonempty tuple of CWG fields')
    if any(type(c) is not int or not 0 <= c <= 9 for c in fields):
        raise ValueError('invalid or reserved CWG')
    return 2048 if 0 in fields else 4 << max(fields)


def review(record):
    r = record['report']
    if (record['status'] != 'completed' or record['geometry_mib'] != [24, 2, 2]
            or not r['stage_ok'] or r['held'] or r['pinned'] or r['error']
            or record['destination_retained'] or r['cache_publication_proven']
            or not r['wait_100ms_observed'] or not r['equal_nonzero_samples']
            or r['line_before'] != 64 or r['line_after'] != 64):
        raise ValueError('outside the reviewed retention scenario')
    stride = r['line_before']
    # CWG was NOT sampled. Enumerate compatible hypothetical aligned line sizes.
    lines = tuple(sorted({cwg_bound((c,)) for c in range(10) if cwg_bound((c,)) >= stride}))
    rows = {}
    for (name, size, occupied), mib in zip(FILES, record['geometry_mib']):
        span = (occupied + PAGE - 1) // PAGE * PAGE
        if span > mib << 20:
            raise ValueError('staged span exceeds grant')
        # Relative to the staged span, never borrow unused allocation padding.
        check = cache_page_envelope.review(0, span, 0, span, stride, PAGE, effect_lines=lines)
        if (check['arithmetic_status'] != 'PASS' or check['domain_status'] != 'PASS'
                or check['page_envelope'] != [0, span] or check['step_interval'] != [0, span]):
            raise ValueError('conditional containment failed')
        rows[name] = dict(bytes=span, steps=check['step_count'],
                          missed_by_file_only=span - (size + stride - 1) // stride * stride)
    total = sum(row['bytes'] for row in rows.values())
    if (total != record['staged_bytes'] or sum(f[1] for f in FILES) != record['source_bytes']
            or any(r[k] * PAGE != total for k in
                   ('checked', 'written', 'verified', 'rechecked', 'cleared', 'zeros'))):
        raise ValueError('retention lengths disagree')
    return dict(overall='PENDING', aligned_line_hypotheses=lines, spans=rows,
                cwg_observed=False, cache_publication_proven=False, boot_ready=False)


def retention():
    path = Path(__file__).resolve().parents[1] / 'trim5-retain-trial/runtime-verification.json'
    return json.loads(path.read_text())


if __name__ == '__main__':
    print(json.dumps(review(retention()), indent=2))
