#!/usr/bin/env python3
"""Execute real core against mock providers, not a kernel module."""
import os
from pathlib import Path
import subprocess
import tempfile

here = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(dir='/tmp/opencode') as tmp:
    exe = Path(tmp) / 'joint'
    subprocess.run([os.environ.get('CC', 'cc'), '-std=gnu11', '-Wall', '-Wextra',
                    '-Werror', '-fsanitize=undefined', '-fno-sanitize-recover=all',
                    str(here / 'test-joint.c'), '-o', str(exe)], check=True)
    subprocess.run([exe], check=True, timeout=10)
