"""One fixed read-only snapshot via direct UID 0 or an authorized existing su."""
import hashlib
import json
from pathlib import Path
import re
import runpy
import shlex
import subprocess
import uuid

ENGINE = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'cma-small-allocation/runner.py'))
FRAME = ENGINE['completion']
NAME = 'trim5-domain-privileged-01'
PREVIOUS = 'trim5-domain-readonly-01'
ERRORS = ('denied', 'missing', 'unavailable')
DOMAINS = ('blocked', 'identity', 'unmanaged', 'DMA', 'unknown') + ERRORS

COMMAND = r'''
export LC_ALL=C
test "$(id -u)" = 0 || exit 21
test "$(uname -r)" = "@RELEASE@" || exit 22
boot=$(cat /proc/sys/kernel/random/boot_id) || exit 23
test -n "$boot" && test "$(getprop sys.boot_completed)" = 1 || exit 24
failure() {
    case "$1" in
        *"Permission denied"|*"Operation not permitted") echo denied;;
        *"No such file or directory") echo missing;;
        *) echo unavailable;;
    esac
}
domain() {
    if value=$(cat "$1/type" 2>&1); then
        case "$value" in
            blocked|identity|unmanaged|DMA|unknown) echo "$value";;
            *) exit 25;;
        esac
    else failure "$value"; fi
}
set -- /sys/kernel/iommu_groups/[0-9]*
test "$#" -le 64 || exit 26
for group do
    test -d "$group" || exit 27
    domain "$group"
done
echo "count=$#"
udc=/sys/class/udc/a600000.dwc3/device
printf 'usb='
if driver=$(readlink "$udc/driver" 2>/dev/null) && test "${driver##*/}" = dwc3; then
    domain "$udc/iommu_group"
else echo unconfirmed; fi
wd=/sys/bus/platform/devices/hypervisor:qcom,gh-watchdog
printf 'driver='
if driver=$(readlink "$wd/driver" 2>/dev/null) && test "${driver##*/}" = gh-watchdog; then
    if flag=$(cat "$wd/disable" 2>&1); then
        case "$flag" in 0) echo enabled;; 1) echo disabled;; *) exit 28;; esac
    else failure "$flag"; fi
else echo unconfirmed; fi
test "$(cat /proc/sys/kernel/random/boot_id)" = "$boot" || exit 29
echo stable=1
'''.replace('@RELEASE@', ENGINE['RELEASE'])


def parse(data):
    rows = data.decode('ascii').split('\n')
    if not 6 <= len(rows) <= 69 or rows[-2:] != ['stable=1', '']:
        raise ValueError('incomplete or oversized observation')
    groups = rows[:-5]
    count, usb, driver = rows[-5:-2]
    if (count != f'count={len(groups)}' or any(group not in DOMAINS for group in groups)
            or usb not in {'usb=' + v for v in (*DOMAINS, 'unconfirmed')}
            or driver not in {'driver=' + v for v in (*ERRORS, 'enabled', 'disabled', 'unconfirmed')}):
        raise ValueError('invalid domain or driver observation')
    return dict(groups=len(groups), default_types={k: groups.count(k) for k in DOMAINS},
                usb_default=usb[4:], driver_flag=driver[7:], hardware_timer_verified=False,
                dma_exclusion_proven=False)


def collect(private, *, consent=False, transport='direct', invoke=subprocess.run):
    if consent is not True:
        raise ValueError('new authorization required')
    if transport not in ('direct', 'existing-su'):
        raise ValueError('unsupported shell transport')
    folder = private / PREVIOUS
    manifest = json.loads((folder / 'artifact-manifest.json').read_text())
    raw = (folder / 'operation.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != manifest['operation.json']:
        raise ValueError('changed prior journal')
    prior = json.loads(raw)
    serial = prior['serial']
    if (prior['status'] != 'completed' or prior['frozen'] is not False
            or prior['completion'] != 'known' or prior['remote_status'] != 0
            or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}', serial)):
        raise ValueError('unverified previous session')
    out = private / NAME
    if out.exists() or out.is_symlink():
        raise FileExistsError('no resume')
    token = uuid.uuid4().hex
    wire = FRAME.render(COMMAND, token)
    if transport == 'existing-su':
        # Keep the completion frame inside the same authorized shell as the reads.
        wire = shlex.join(['su', '-c', wire])
    state = dict(status='pending', frozen=True, token=token, serial=serial, command=COMMAND,
                 transport=transport,
                 scope='one UID 0 shell: default domain types and driver flag', timeout=25)
    ENGINE['write_new'](private / (NAME + '-authorization.json'), json.dumps(state).encode())
    journal = ENGINE['Journal'](out, state)
    try:
        proc = invoke(['/usr/bin/adb', '-s', serial, 'shell', '-T', wire],
                      capture_output=True, input=b'', timeout=25)
        journal.capture(1, proc.stdout, proc.stderr)
        if proc.returncode:
            raise RuntimeError('transport failure')
        data, rc = FRAME.parse(proc.stdout, token)
        state.update(completion='known', remote_status=rc)
        if rc or proc.stderr:
            raise RuntimeError('remote failure')
        report = parse(data)
        state.update(status='completed', frozen=False, report=report)
        journal.save(state)
        return report
    except BaseException as exc:
        if isinstance(exc, subprocess.TimeoutExpired):
            journal.capture(1, exc.stdout or b'', exc.stderr or b'')
        state.update(status='stopped', frozen=True, error=type(exc).__name__)
        journal.save(state)
        raise
