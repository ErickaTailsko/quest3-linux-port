"""Host only. Never place the DT-bearing binary under public sources."""
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

here = Path(__file__).resolve().parent
root = here.parents[1]
if len(sys.argv) != 2 or not sys.argv[1].isdigit():
    raise SystemExit('supply a new local build number')
os.umask(0o077)
private = root / 'private-diagnostics' / ('trim5-retain-build-' + sys.argv[1])
src = private / 'src'
out = root / '.work' / ('trim5-retain-stock-' + sys.argv[1])
module = src / here.name
src.mkdir(parents=True)
shutil.copytree(root / '.work/trim5-pattern-stock-01', out, symlinks=True)
module.mkdir()
for name in ('Makefile', 'stage.h', 'inputs.S', 'joint.c', 'trial.c', 'stage.c',
             'stream.c', 'review.c', '../trim5-joint-fit/joint.c', '../trim5-joint-fit/joint.h',
             '../trim5-stream/stream.c', '../trim5-stream/stream.h', '../trim5-stream/review.c',
             '../layout-review/returned-layout-core.h'):
    (module / name).parent.mkdir(exist_ok=True)
    shutil.copy2(here / name, module / name)
sources = runpy.run_path(str(here.parent / 'trim5-stream/test-stream.py'))['sources']()
for name, blob in zip(('image.bin', 'initrd.bin', 'template.bin'), sources):
    with (module / name).open('xb') as output:
        output.write(blob)
cmd = ['tools/q3make', '-j2', 'V=1', 'HOSTCFLAGS=-O2 -Wno-deprecated-declarations',
       'M=' + str(module), 'modules']
with (private / 'build.json').open('x') as log:
    json.dump(dict(argv=cmd, out=str(out)), log)
with (private / 'compile.log').open('xb') as log:
    subprocess.run(cmd, cwd=root, env=dict(os.environ, Q3_OUT=str(out)),
                   stdout=log, stderr=subprocess.STDOUT, check=True)
print('Private build bytes:', (module / 'q3_retain_trial.ko').stat().st_size)
