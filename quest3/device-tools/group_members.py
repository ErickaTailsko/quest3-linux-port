"""Single read-only IOMMU membership snapshot. Keep OF paths in private evidence."""
from collections import Counter
import hashlib
import json
import re
import shlex
import subprocess
import uuid

import domain_snapshot as prior

NAME = 'trim5-group-members-01'
COMMAND = r'''
export LC_ALL=C
test "$(id -u)" = 0 || exit 21
test "$(uname -r)" = "@RELEASE@" || exit 22
boot=$(cat /proc/sys/kernel/random/boot_id) || exit 23
test -n "$boot" && test "$(getprop sys.boot_completed)" = 1 || exit 24
base=/sys/kernel/iommu_groups
dt=/sys/firmware/devicetree/base
record() {
    node=-
    reverse=-
    if link=$(readlink -f "$2/iommu_group" 2>/dev/null) && test -d "$link"; then
        case "$link" in "$base"/*) reverse=${link##*/};; esac
    fi
    if link=$(readlink -f "$2/of_node" 2>/dev/null) && test -d "$link"; then
        case "$link" in "$dt"/*) node=${link#"$dt"};; esac
    fi
    printf '%s\t%s\t%s\n' "$1" "$reverse" "$node"
}
set -- "$base"/[0-9]*
test "$#" -le 64 || exit 25
groups_count=$#
members=0
for group do
    test -d "$group/devices" || exit 26
    if kind=$(cat "$group/type" 2>/dev/null); then
        case "$kind" in DMA|identity|unmanaged|blocked|unknown) ;; *) exit 27;; esac
    else kind=unavailable; fi
    printf 'g\t%s\t%s\n' "${group##*/}" "$kind"
    for member in "$group"/devices/*; do
        test -L "$member" || continue
        members=$((members+1))
        test "$members" -le 192 || exit 28
        record m "$member"
    done
done
usb=/sys/class/udc/a600000.dwc3/device
if driver=$(readlink "$usb/driver" 2>/dev/null) && test "${driver##*/}" = dwc3; then
    record u "$usb"
else printf 'u\t-\t-\n'; fi
channels=0
for chan in /sys/class/dma/*; do
    test -d "$chan" || continue
    channels=$((channels+1))
    test "$channels" -le 128 || exit 29
    record d "$chan/device"
done
test "$(cat /proc/sys/kernel/random/boot_id)" = "$boot" || exit 30
printf 'stable\t%s\t%s\t%s\n' "$groups_count" "$members" "$channels"
'''.replace('@RELEASE@', prior.ENGINE['RELEASE'])


def parse(data):
    if not data.endswith(b'\n') or len(data) > 512*1024:
        raise ValueError('invalid receipt size')
    rows = data[:-1].decode('ascii').split('\n')
    groups, members, channels = {}, [], []
    usb = current = None
    for line in rows[:-1]:
        tag, key, value = line.split('\t')
        if key != '-' and not re.fullmatch(r'0|[1-9][0-9]{0,9}', key):
            raise ValueError('invalid group index')
        if tag == 'g':
            if (usb or key == '-' or key in groups or
                    value not in ('DMA', 'identity', 'unmanaged', 'blocked', 'unknown', 'unavailable')):
                raise ValueError('invalid group header')
            groups[key] = value
            current = key
            continue
        if value != '-' and (not value.startswith('/') or not value.isprintable()
                             or set(value[1:].split('/')) & {'', '.', '..'}):
            raise ValueError('invalid node reference')
        if tag == 'm' and current and not usb:
            if key not in ('-', current):
                raise ValueError('inconsistent reverse membership')
            members.append((current, key, value))
        elif tag == 'u' and not usb:
            usb = (key, value)
        elif tag == 'd' and usb:
            channels.append((key, value))
        else:
            raise ValueError('unexpected record order')
    if (not usb or not 1 <= len(groups) <= 64 or not 1 <= len(members) <= 192
            or len(channels) > 128 or any(k != '-' and k not in groups for k, _ in [usb, *channels])
            or rows[-1] != f'stable\t{len(groups)}\t{len(members)}\t{len(channels)}'):
        raise ValueError('incomplete group snapshot')
    return groups, members, usb, channels


def collect(private, *, consent=False, invoke=subprocess.run):
    if consent is not True:
        raise ValueError('new consent required')
    folder = private / prior.NAME
    raw = (folder / 'operation.json').read_bytes()
    manifest = json.loads((folder / 'artifact-manifest.json').read_bytes())
    if hashlib.sha256(raw).hexdigest() != manifest['operation.json']:
        raise ValueError('prior journal changed')
    last = json.loads(raw)
    serial = last['serial']
    if (last['status'] != 'completed' or last['frozen'] is not False or last['completion'] != 'known'
            or last['remote_status'] != 0 or last['transport'] != 'existing-su'
            or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}', serial)):
        raise ValueError('prior session not verified')
    out = private / NAME
    if out.exists() or out.is_symlink():
        raise FileExistsError('no resume')
    token = uuid.uuid4().hex
    wire = shlex.join(['su', '-c', prior.FRAME.render(COMMAND, token)])
    state = dict(status='pending', frozen=True, token=token, serial=serial, command=COMMAND,
                 scope='one read-only IOMMU membership and USB/DMA OF link snapshot',
                 transport='existing-su', timeout=25)
    prior.ENGINE['write_new'](private / (NAME+'-authorization.json'), json.dumps(state).encode())
    journal = prior.ENGINE['Journal'](out, state)
    try:
        proc = invoke(['/usr/bin/adb', '-s', serial, 'shell', '-T', wire],
                      capture_output=True, input=b'', timeout=25)
        journal.capture(1, proc.stdout, proc.stderr)
        if proc.returncode:
            raise RuntimeError('transport failure')
        payload, rc = prior.FRAME.parse(proc.stdout, token)
        state.update(completion='known', remote_status=rc)
        if rc or proc.stderr:
            raise RuntimeError('remote failure')
        groups, members, usb, channels = parse(payload)
        report = dict(groups=len(groups), types=Counter(groups.values()), members=len(members),
                      reverse_confirmed=sum(g == k for g, k, _ in members),
                      member_nodes=sum(n != '-' for _, _, n in members),
                      usb_type=groups.get(usb[0]), channels=len(channels),
                      channel_nodes=sum(n != '-' for _, n in channels))
        state.update(status='completed', frozen=False, report=report)
        journal.save(state)
        return report
    except BaseException as exc:
        if isinstance(exc, subprocess.TimeoutExpired):
            journal.capture(1, exc.stdout or b'', exc.stderr or b'')
        state.update(status='stopped', frozen=True, error=type(exc).__name__)
        journal.save(state)
        raise
