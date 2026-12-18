"""One bounded, unprivileged console collection. Never requests a reboot."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import uuid

HERE = Path(__file__).resolve().parent
ENGINE = runpy.run_path(str(HERE.parent / 'cma-small-allocation/runner.py'))
FRAME = ENGINE['completion']
PRIVATE = HERE.parents[1] / 'private-diagnostics'
LIMIT = 131072
TIMEOUT = 60

# One remote shell. An open descriptor narrows the race with directory cleanup;
# fstat and data refer to the same open file. No directory contents are copied.
COMMAND = r'''
test "$(id -u)" = 2000 || exit 21
test "$(uname -r)" = "@RELEASE@" || exit 22
boot=$(cat /proc/sys/kernel/random/boot_id) || exit 23
stamp() {
    read up rest < /proc/uptime || exit 24
    printf 'uptime=%s completed=%s\n' "$up" "$(getprop sys.boot_completed)"
}
printf 'boot=%s\n' "$boot"
stamp
grep -q ' /sys/fs/pstore pstore ' /proc/self/mounts || exit 25
file=/sys/fs/pstore/console-ramoops-0
emit() {
    n=$(stat -Lc %s /proc/self/fd/0) || exit 26
    test "$n" -gt 0 && test "$n" -le @LIMIT@ || exit 27
    printf 'bytes=%s\n' "$n"
    base64 || exit 28
    printf '\nend\n'
}
if test -L "$file"; then exit 29
elif test -f "$file"; then emit < "$file" || exit 30
else printf 'record=unconfirmed\n'
fi
stamp
test "$(cat /proc/sys/kernel/random/boot_id)" = "$boot" || exit 31
printf 'same_boot=1\n'
'''.replace('@RELEASE@', ENGINE['RELEASE']).replace('@LIMIT@', str(LIMIT))

STAMP = rb'uptime=([0-9]{1,12})\.([0-9]{2}) completed=([01]?)\n'


def parse(data):
    match = re.fullmatch(
        rb'boot=[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}\n' + STAMP +
        rb'(?:record=unconfirmed\n|bytes=([1-9][0-9]{0,5})\n([A-Za-z0-9+/=\n]+)\nend\n)' +
        STAMP + rb'same_boot=1\n', data)
    if not match:
        raise ValueError('incomplete console observation')
    sec, frac, before, size, encoded, end, tail, after = match.groups()
    start_cs, end_cs = int(sec + frac), int(end + tail)
    if end_cs < start_cs or (before == b'1' and after != b'1'):
        raise ValueError('inconsistent boot timeline')
    payload = None
    if size:
        if int(size) > LIMIT:
            raise ValueError('oversized console')
        compact = encoded.replace(b'\n', b'')
        payload = base64.b64decode(compact, validate=True)
        if len(payload) != int(size) or base64.b64encode(payload) != compact:
            raise ValueError('invalid console encoding or length')
    return dict(record='captured' if payload else 'unconfirmed',
                start_cs=start_cs, end_cs=end_cs,
                completed_before=before.decode() or 'unknown',
                completed_after=after.decode() or 'unknown',
                bytes=len(payload) if payload else 0,
                sha256=hashlib.sha256(payload).hexdigest() if payload else None,
                before_consumers_proven=False, retention_proven=False), payload


def collect(private, serial, *, consent=False, invoke=subprocess.run):
    if consent is not True or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}', serial):
        raise ValueError('explicit consent and pinned device required')
    out = private / 'trim5-early-console-01'
    guard = private / 'trim5-early-console-authorization-01.json'
    if out.exists() or out.is_symlink():
        raise FileExistsError('no resume')
    token = uuid.uuid4().hex
    state = dict(token=token, serial=serial, status='pending', timeout=TIMEOUT,
                 scope='one shell console read', command=COMMAND, frozen=True)
    ENGINE['write_new'](guard, json.dumps(state).encode())
    journal = ENGINE['Journal'](out, state)
    try:
        proc = invoke(['/usr/bin/adb', '-s', serial, 'wait-for-device', 'shell', '-T',
                       FRAME.render(COMMAND, token)], input=b'', capture_output=True, timeout=TIMEOUT)
        journal.capture(1, proc.stdout, proc.stderr)
        if proc.returncode:
            raise RuntimeError('transport failure')
        data, code = FRAME.parse(proc.stdout, token)
        state.update(completion='known', remote_status=code)
        if code or proc.stderr:
            raise RuntimeError('remote failure')
        report, payload = parse(data)
        if payload:
            ENGINE['write_new'](out / 'console.bin', payload)
        state.update(status='completed', report=report, frozen=False)
        journal.save(state)
        return report
    except BaseException as exc:
        state.update(status='stopped', frozen=True, error=type(exc).__name__)
        if isinstance(exc, subprocess.TimeoutExpired):
            journal.capture(1, exc.stdout or b'', exc.stderr or b'')
        journal.save(state)
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--consent-one-console-read', action='store_true', required=True)
    args = parser.parse_args()
    os.umask(0o077)
    prior = PRIVATE / 'trim5-pstore-access-01'
    raw = (prior / 'operation.json').read_bytes()
    files = json.loads((prior / 'artifact-manifest.json').read_text())['files']
    previous = json.loads(raw)
    if (hashlib.sha256(raw).hexdigest() != files['operation.json']['sha256']
            or previous['status'] != 'completed' or previous['report']['mount'] != 'visible'):
        raise SystemExit('unverified prior shell check')
    try:
        result = collect(PRIVATE, previous['serial'], consent=args.consent_one_console_read)
    except Exception as exc:
        raise SystemExit('Stopped; do not retry: ' + type(exc).__name__) from None
    print(json.dumps({k: v for k, v in result.items() if k != 'sha256'}))
