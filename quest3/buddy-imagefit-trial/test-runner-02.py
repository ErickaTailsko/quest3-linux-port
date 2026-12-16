#!/usr/bin/env python3
"""Run the full fake transaction/freeze suite under the fresh exact-DT wrapper."""
from pathlib import Path

here = Path(__file__).resolve().parent
original = here / 'test-runner.py'
text = original.read_text()
assert text.count("'runner.py'") == 2
assert text.count("'dtb-anchor-review.json'") == 1
text = text.replace("'runner.py'", "'runner-02.py'")
text = text.replace("'dtb-anchor-review.json'", "'dtb-anchor-review-02.json'")
namespace = {'__file__': str(__file__), '__name__': '__main__'}
exec(compile(text, str(original) + ':intent02-policy', 'exec'), namespace)
policy = namespace['policy']
assert policy.original.DTB_HASH == '521dfc227194c204caa2838349f92d653c064bce9aeea7c8e509aec3064d87d8'
assert policy.DTB_HASH == 'e0974cc9231a10836836d6cbe4e32cbb822314f510da7f95c3eccbee120e937b'
assert policy.MODULE_HASH == policy.original.MODULE_HASH
print('PASS buddy intent02: original artifact/runner unchanged, new exact DT, old hash refused, no guard reuse')
