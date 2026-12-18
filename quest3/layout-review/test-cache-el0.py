"""Optional cross-build and QEMU user-mode checks. No device transport."""
from pathlib import Path
import re
import subprocess
import tempfile


source = Path(__file__).with_name('cache-el0.c')
with tempfile.TemporaryDirectory() as tmp:
    executable = Path(tmp) / 'sample'
    subprocess.run(['aarch64-linux-gnu-gcc', '-O2', '-Wall', '-Wextra', '-Werror',
                    '-static', '-mbranch-protection=standard', str(source), '-o', str(executable)],
                   check=True)
    # QEMU 11.1.3: max exercises unavailable CWG and a different DminLine.
    for cpu, expected in [('cortex-a53', (64, 64, 0)), ('max', (32, 0, 1))]:
        data = subprocess.check_output(['qemu-aarch64', '-cpu', cpu, executable], timeout=10)
        match = re.fullmatch(rb'schema=1 scope=el0 dmin_bytes=(\d+) cwg_bytes=(\d+) mte_hwcap=([01])\n', data)
        if not match:
            raise ValueError('unexpected sample format')
        dmin, cwg, mte = map(int, match.groups())
        if (dmin, cwg, mte) != expected:
            raise ValueError(f'unexpected QEMU profile: {cpu} {dmin} {cwg} {mte}')
        print(cpu, data.decode().strip())
