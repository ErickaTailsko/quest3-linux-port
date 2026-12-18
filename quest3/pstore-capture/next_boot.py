"""Single unprivileged observation across a user-managed boot. No reset command."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import time
import uuid

import early_console as console


ENGINE = console.ENGINE
FRAME = console.FRAME
NAME = 'trim5-next-console-01'
EXTENDED = 'trim5-next-console-03'
RECONNECTED = 'trim5-next-console-04'
BOOT = rb'[a-f0-9]{8}-([a-f0-9]{4}-){3}[a-f0-9]{12}'
BASELINE = '''test "$(id -u)" = 2000 || exit 21
test "$(uname -r)" = "%s" || exit 22
test "$(getprop sys.boot_completed)" = 1 || exit 32
cat /proc/sys/kernel/random/boot_id''' % ENGINE['RELEASE']


def collect(private, serial, *, consent=False, invoke=subprocess.run, ready=None, visibility=False,
            expected_boot=None, clock=time.monotonic_ns, reconnected=False):
    if consent is not True or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}', serial):
        raise ValueError('consent and pinned device required')
    extended = expected_boot is not None
    if reconnected and not extended:
        raise ValueError('reconnection requires verified boot')
    if extended and (not visibility or not re.fullmatch(BOOT + rb'\n', expected_boot)):
        raise ValueError('extended observation requires verified prior boot')
    if visibility:
        import console_visibility as protocol
        name = EXTENDED if extended else 'trim5-next-console-02'
        if reconnected:
            name = RECONNECTED
    else:
        protocol = console
        name = NAME
    out = private / name
    if out.exists() or out.is_symlink():
        raise FileExistsError('no resume')
    state = dict(serial=serial, attempt=uuid.uuid4().hex, status='pending',
                 frozen=True, scope='one console after manual boot', events=[])
    state['protocol'] = name
    ENGINE['write_new'](private / (name + '-authorization.json'), json.dumps(state).encode())
    journal = ENGINE['Journal'](out, state)
    origin = clock()

    def step(label, args, timeout, command=None):
        entry = dict(label=label, timeout=timeout, completion='pending',
                     remote_shell=bool(command), start_ns=clock() - origin)
        argv = ['/usr/bin/adb', '-s', serial, *args]
        if command:
            entry['token'] = uuid.uuid4().hex
            argv += ['shell', '-T', FRAME.render(command, entry['token'])]
        state['events'].append(entry)
        journal.save(state)
        index = len(state['events'])
        try:
            proc = invoke(argv, input=b'', capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired as exc:
            entry.update(end_ns=clock() - origin, timed_out=True)
            journal.capture(index, exc.stdout or b'', exc.stderr or b'')
            raise
        entry['end_ns'] = clock() - origin
        journal.capture(index, proc.stdout, proc.stderr)
        if proc.returncode:
            raise RuntimeError('transport failure')
        data, status = FRAME.parse(proc.stdout, entry['token']) if command else (proc.stdout, 0)
        entry.update(completion='known', remote_status=status,
                     sha256=hashlib.sha256(data).hexdigest())
        journal.save(state)
        if status or proc.stderr or (not command and data):
            raise RuntimeError('unexpected response')
        return data

    try:
        old = step('baseline', [], 15, BASELINE)
        if not re.fullmatch(BOOT + rb'\n', old):
            raise ValueError('invalid baseline')
        if extended and old != expected_boot:
            raise ValueError('boot changed before arming')
        # Reject a cable disconnect before any access to the console file.
        anchor = 'boot=$(cat /proc/sys/kernel/random/boot_id) || exit 23\n'
        if protocol.COMMAND.count(anchor) != 1:
            raise ValueError('unexpected collector')
        check = ('printf "%s\\n" "$boot" | grep -Eq "^' + BOOT.decode() + '$" && '
                 'test "$boot" != "' + old.strip().decode() +
                 '" || exit 33\n')
        command = protocol.COMMAND.replace(anchor, anchor + check)
        state.update(status='awaiting_disconnect', command=command)
        journal.save(state)
        if ready:
            ready()
        step('disconnect', ['wait-for-disconnect'], 300 if extended else 120)
        if extended:
            state['status'] = 'awaiting_reconnect'
            step('reconnect', ['wait-for-device'], 180)
            state['status'] = 'capturing'
            data = step('capture', [], 15, command)
        else:
            data = step('capture', ['wait-for-device'], 120, command)
        report, payload = protocol.parse(data)
        if data.startswith(b'boot=' + old):
            raise ValueError('same boot')
        report.update(changed_boot=True, consecutive_boots_proven=False)
        if payload:
            ENGINE['write_new'](out / 'console.bin', payload)
        state.update(status='completed', report=report, frozen=False)
        journal.save(state)
        return report
    except BaseException as exc:
        state['stopped_at'] = state['events'][-1]['label'] if state['events'] else 'start'
        state.update(status='stopped', frozen=True, error=type(exc).__name__)
        journal.save(state)
        raise


def pinned_serial(private):
    prior = private / 'trim5-early-console-01'
    files = json.loads((prior / 'artifact-manifest.json').read_text())['files']
    raw = (prior / 'operation.json').read_bytes()
    state = json.loads(raw)
    if (hashlib.sha256(raw).hexdigest() != files['operation.json']['sha256']
            or state['status'] != 'completed' or state['frozen']
            or state['command'] != console.COMMAND or state['completion'] != 'known'
            or state['remote_status'] != 0):
        raise ValueError('prior collection not verified')
    return state['serial']


def verified_followup(private):
    serial = pinned_serial(private)
    for folder in (NAME, 'trim5-console-visibility-01', 'trim5-reporter-time-01'):
        prior = private / folder
        files = json.loads((prior / 'artifact-manifest.json').read_text())['files']
        raw = (prior / 'operation.json').read_bytes()
        state = json.loads(raw)
        if (hashlib.sha256(raw).hexdigest() != files['operation.json']['sha256']
                or state['status'] != 'completed' or state['frozen'] or state['serial'] != serial):
            raise ValueError('prior observation not verified')
    return serial


def verified_recheck(private):
    """Accept only the archived local wait timeout and the separate completed check."""
    serial = verified_followup(private)
    prior = private / 'trim5-next-console-02'
    check = private / 'trim5-boot-recheck-01'
    for folder in (prior, check):
        files = json.loads((folder / 'artifact-manifest.json').read_text())['files']
        for key in ('operation.json', '01.stdout', '01.stderr'):
            if hashlib.sha256((folder / key).read_bytes()).hexdigest() != files[key]['sha256']:
                raise ValueError('changed evidence')
        if (folder / '01.stderr').read_bytes():
            raise ValueError('unexpected diagnostic output')
    raw = (prior / 'operation.json').read_bytes()
    stopped = json.loads(raw)
    first, last = stopped['events']
    current = json.loads((check / 'operation.json').read_text())
    if (stopped['serial'] != serial or stopped['status'] != 'stopped' or not stopped['frozen']
            or stopped['error'] != 'TimeoutExpired' or first['label'] != 'baseline'
            or first['completion'] != 'known' or first['remote_status'] != 0
            or last != dict(label='disconnect', timeout=120, completion='pending')
            or current['serial'] != serial or current['status'] != 'completed' or current['frozen']
            or current['completion'] != 'known' or current['remote_status'] != 0
            or current['prior_sha256'] != hashlib.sha256(raw).hexdigest()):
        raise ValueError('unexpected previous attempt or recheck')
    old, code = FRAME.parse((prior / '01.stdout').read_bytes(), first['token'])
    data, status = FRAME.parse((check / '01.stdout').read_bytes(), current['token'])
    if (code or status or not re.fullmatch(BOOT + rb'\n', old)
            or not re.fullmatch(rb'boot=' + BOOT + rb'\nuptime=\d+\.\d{2}\ncompleted=yes\nstable=yes\n', data)
            or data.startswith(b'boot=' + old)):
        raise ValueError('missing verified boot change')
    return serial, data.splitlines()[0][5:] + b'\n'


def verified_reconnection(private):
    """Only the archived local device-selection rejection precedes attempt 04."""
    serial, expected = verified_recheck(private)
    prior = private / EXTENDED
    guard = json.loads((private / (EXTENDED + '-authorization.json')).read_text())
    state = json.loads((prior / 'operation.json').read_text())
    event, = state['events']
    if (state['serial'] != serial or guard['serial'] != serial or guard['attempt'] != state['attempt']
            or state['protocol'] != EXTENDED or state['status'] != 'stopped' or not state['frozen']
            or state['error'] != 'RuntimeError' or state['stopped_at'] != 'baseline'
            or event['label'] != 'baseline' or event['completion'] != 'pending'
            or event.get('timed_out') or (prior / '01.stdout').read_bytes()
            or (prior / '01.stderr').read_bytes() != f"adb: device '{serial}' not found\n".encode()):
        raise ValueError('prior device selection failure not established')
    return serial, expected


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument('--consent-next-console', action='store_true')
    choice.add_argument('--consent-next-visibility', action='store_true')
    choice.add_argument('--consent-extended-console', action='store_true')
    choice.add_argument('--consent-reconnected-console', action='store_true')
    args = parser.parse_args()
    os.umask(0o077)
    try:
        expected = None
        if args.consent_reconnected_console:
            serial, expected = verified_reconnection(console.PRIVATE)
        elif args.consent_extended_console:
            serial, expected = verified_recheck(console.PRIVATE)
        else:
            select = verified_followup if args.consent_next_visibility else pinned_serial
            serial = select(console.PRIVATE)
        result = collect(console.PRIVATE, serial, expected_boot=expected,
                         consent=any(vars(args).values()), reconnected=args.consent_reconnected_console,
                         visibility=not args.consent_next_console,
                         ready=lambda: print('Baseline confirmed; waiting for disconnect.', flush=True))
    except Exception as exc:
        raise SystemExit('Stopped; do not retry: ' + type(exc).__name__) from None
    print(json.dumps({k: v for k, v in result.items() if k != 'sha256'}))
