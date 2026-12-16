#!/usr/bin/env python3
"""Verify a separate trim5 Image against the exact protected trim4 configuration."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location('trim4', Path(__file__).with_name('verify-usb-trim4.py'))
trim4 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trim4)


def verify(out):
    old = (trim4.REPO / 'quest3/configs/usb-trim4.config').read_bytes()
    if hashlib.sha256(old).hexdigest() != '74e65593f54c827c750a1a4a21b1a1a734be5a0994f795eeead9fa0cf22498ac':
        raise ValueError('trim4 configuration changed')
    expected = old.replace(b'CONFIG_IKHEADERS=y\n', b'# CONFIG_IKHEADERS is not set\n')
    if old == expected or (out / '.config').read_bytes() != expected:
        raise ValueError('expected IKHEADERS-only change')
    result = trim4.base.verify(out, 'usb-trim5', image_only=True)
    commands = {name: trim4.check_command((out / name).read_text()) for name in trim4.COMMANDS}
    unit = 2 * 1024 * 1024
    request = ((int(result['image_size'], 16) + unit - 1) // unit) * unit
    result.pop('image_entry')
    result.pop('image_entry_is_legacy_layout_reference_not_selected_destination')
    return dict(result, checked_provider_commands=commands, only_delta='CONFIG_IKHEADERS=y -> n',
                rounded_request_bytes=request, request_pages=request // 4096,
                nominal_aligned_starts_in_empty_32MiB_pool=(32 * 1024 * 1024 - request) // unit + 1,
                current_capacity_measured=False, allocation_authorized=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    print(json.dumps(verify(parser.parse_args().out), indent=2))
