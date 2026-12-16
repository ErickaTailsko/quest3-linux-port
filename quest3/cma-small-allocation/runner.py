#!/usr/bin/env python3
"""One explicitly consented small-CMA trial; fixed artifact, no retry or resume."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import uuid

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    'small_completion', REPO / 'quest3/cma-identity-query/transport_protocol.py')
completion = importlib.util.module_from_spec(spec)
spec.loader.exec_module(completion)

NAME = 'q3_cma_small'
MODULE_HASH = '6f14aed728153e3a6f91c4799ad5b0bee3886e8531a47d55a4c016dfc01075b4'
MODULE_BYTES = 290808
RELEASE = '5.10.246-gd7102a837402'
CONFIG_GZ = 'a8fc09c1b78fb07216b9dfaef2f91a8108780471aa8e157589924ac8042c6260'
# Exact new raw FDT, compared in 2026-11-30-dtb-anchor-comparison.md.
# No wildcard/normalization: another boot's capability IDs can require review.
DTB_HASH = '94146e12b63c956f21c66601eac354044702d0d520e25d93f693e6088ea64741'
SYSFS = '/sys/kernel/' + NAME
BOOT_FILE = '/proc/sys/kernel/random/boot_id'
LIMIT = 1024 * 1024
REPORT_GEOMETRY = 'bytes=2097152 pages=512 align_order=9'
REMOTE_PREFIX = '/data/local/tmp/eris-cma-small-'
TRIAL_SCOPE = 'one 2 MiB trial'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def parse_report(data, attempt):
    completion.validate_token(attempt)
    if not isinstance(data, bytes) or len(data) > 1024:
        raise ValueError('report type/size')
    pattern = (
        rb'schema=1 attempt=' + attempt.encode() + b' ' + REPORT_GEOMETRY.encode() + rb'\n'
        rb'identity=([01]) error=(0|-[1-9][0-9]{0,3}) alloc_calls=([01]) acquired=([01]) '
        rb'range_valid=([01]) release_calls=([01]) release_ok=([01]) held=([01]) pinned=([01]) '
        rb'alloc_ns=(0|[1-9][0-9]{0,19}) release_ns=(0|[1-9][0-9]{0,19})\n'
        rb'payload_access=0 hard_deadline_proven=0 capacity_32mib_proven=0 '
        rb'dma_safety_proven=0 cache_publication_proven=0 boot_ready=0\n')
    match = re.fullmatch(pattern, data)
    if not match:
        raise ValueError('foreign/noncanonical report')
    identity, error, alloc, acquired, valid, release, ok, held, pinned, at, rt = map(int, match.groups())
    if max(at, rt) >= 1 << 64:
        raise ValueError('duration overflow')
    if not identity:
        if error not in (-2, -22, -11) or any((alloc, acquired, valid, release, ok, held, pinned, at, rt)):
            raise ValueError('inconsistent identity rejection')
        outcome = 'identity-rejected'
    elif not alloc:
        if error != -11 or any((acquired, valid, release, ok, held, pinned, at, rt)):
            raise ValueError('inconsistent pin rejection')
        outcome = 'pin-rejected'
    elif not acquired:
        if error or any((valid, release, ok, held, pinned, rt)):
            raise ValueError('inconsistent NULL allocation')
        outcome = 'allocation-null'
    elif not release:
        raise ValueError('unfinished acquisition is not a completed report')
    elif ok:
        if held or pinned or error != (0 if valid else -34):
            raise ValueError('inconsistent release success')
        outcome = 'pair-observed' if valid else 'invalid-range-released'
    else:
        if not held or not pinned or error != -5:
            raise ValueError('inconsistent residual ownership')
        outcome = 'release-failed-retained'
    return dict(outcome=outcome, identity=bool(identity), error=error,
                alloc_calls=alloc, acquired=bool(acquired), range_valid=bool(valid),
                release_calls=release, release_ok=bool(ok), held=bool(held),
                pinned=bool(pinned), alloc_ns=at, release_ns=rt,
                cleanup_safe=not held and not pinned,
                capacity_32mib_proven=False, boot_ready=False)


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def write_new(path, data):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    sync_directory(path.parent)


class Journal:
    def __init__(self, out, state):
        self.out = out
        self.broken = False
        out.mkdir(mode=0o700, exist_ok=False)
        sync_directory(out.parent)
        self.save(state)

    def save(self, state):
        if self.broken:
            raise RuntimeError('journal failure latched')
        try:
            p = self.out / 'operation.json.new'
            with p.open('w') as stream:
                json.dump(state, stream, indent=2)
                stream.write('\n')
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(p, self.out / 'operation.json')
            sync_directory(self.out)
        except BaseException:
            self.broken = True
            raise

    def capture(self, index, stdout, stderr):
        try:
            write_new(self.out / f'{index:02d}.stdout', stdout)
            write_new(self.out / f'{index:02d}.stderr', stderr)
        except BaseException:
            self.broken = True
            raise


class AdbTransport:
    """No probing fallback, adb root, detached commands, polling or retry."""
    def __init__(self, adb, serial):
        if not re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}', serial):
            raise ValueError('invalid serial')
        self.adb, self.serial = str(adb), serial

    def enumerate(self):
        return subprocess.run([self.adb, 'devices', '-l'], capture_output=True, timeout=15)

    def remote(self, command, token, payload, label):
        # ADB joins remote arguments: give it one correctly quoted command string.
        wire_command = shlex.join(['su', '-c', completion.render(command, token)])
        return subprocess.run([self.adb, '-s', self.serial, 'shell', '-T', wire_command],
                              input=payload, capture_output=True,
                              timeout=60 if label == 'insert-once' else 15)


def run(out, guard, payload, transport, *, consent=False, journal_factory=Journal):
    """Single lifetime only. No cleanup in finally; every failure stops all calls."""
    if consent is not True or len(payload) != MODULE_BYTES or digest(payload) != MODULE_HASH:
        raise ValueError('explicit consent and exact reviewed module required')
    if out.exists() or out.is_symlink():
        raise ValueError('evidence directory already exists; no resume')
    attempt = uuid.uuid4().hex
    directory = REMOTE_PREFIX + attempt
    remote = directory + '/' + NAME + '.ko'
    state = dict(schema=1, attempt=attempt, serial=transport.serial, module_sha256=MODULE_HASH,
                 expected_config_gz_sha256=CONFIG_GZ, expected_dtb_sha256=DTB_HASH,
                 status='preflight', events=[], boot_id=None, directory=directory,
                 directory_identity=None, remote_file=remote, directory_created=False,
                 transfer_completed=False, insertion_attempts=0, removal_attempts=0,
                 module_absence_confirmed=False, temporary_cleanup_confirmed=False,
                 allocation_pair_observed=False, capacity_32mib_proven=False, boot_ready=False)
    # A fixed exclusive local consumption record blocks accidental fresh-directory
    # retries as well as restart/resume of this authorization.
    write_new(guard, (json.dumps(dict(attempt=attempt, out=str(out),
                                    module_sha256=MODULE_HASH, scope=TRIAL_SCOPE)) + '\n').encode())
    journal = journal_factory(out, state)

    def step(label, action=None, payload=None, directory_guard=False):
        if journal.broken or state['status'] == 'stopped':
            raise RuntimeError('frozen: no more transport')
        token = uuid.uuid4().hex
        command = action
        if action is not None:
            guards = []
            if state['boot_id']:
                guards.append('test "$(cat ' + BOOT_FILE + ')" = ' +
                              shlex.quote(state['boot_id']) + ' || exit 125')
            if directory_guard:
                identity = state['directory_identity']
                if not identity:
                    raise ValueError('no confirmed directory identity')
                guards.extend(['test ! -L ' + directory + ' || exit 126',
                               'test "$(stat -c %d:%i:%u:%a ' + directory + ')" = ' +
                               shlex.quote(identity) + ' || exit 126'])
            command = '\n'.join(guards + [action])
        event = dict(label=label, command=command, token=token, completion='pending',
                     input_bytes=0 if payload is None else len(payload))
        state['events'].append(event)
        journal.save(state)  # Durable intent before even a read.
        try:
            result = (transport.enumerate() if action is None else
                      transport.remote(command, token, payload, label))
        except subprocess.TimeoutExpired as error:
            journal.capture(len(state['events']), error.stdout or b'', error.stderr or b'')
            event['completion'] = 'unknown-timeout'
            raise RuntimeError('ADB timeout; remote completion unknown, no further commands') from error
        oversized = len(result.stdout) > LIMIT or len(result.stderr) > LIMIT
        journal.capture(len(state['events']), result.stdout[:LIMIT], result.stderr[:LIMIT])
        if result.returncode or oversized:
            event['completion'] = 'unknown-transport'
            raise RuntimeError('ADB status/output rejected; no further commands')
        if action is None:
            data, code = result.stdout, 0
            event['completion_kind'] = 'local-device-enumeration-only'
        else:
            data, code = completion.parse(result.stdout, token)
            event['completion_kind'] = 'foreground-shell-frame'
        event.update(completion='known', returncode=code, stdout_sha256=digest(data))
        journal.save(state)
        if code:
            raise RuntimeError('remote guard/command failed: ' + str(code))
        return data

    def absent():
        data = step('module-absent',
                    'test ! -e /sys/module/' + NAME + ' && test ! -L /sys/module/' + NAME +
                    ' && test ! -e ' + SYSFS + ' && test ! -L ' + SYSFS)
        if data:
            raise ValueError('unexpected absence output')

    def boot_checkpoint(label):
        value = step(label, 'cat ' + BOOT_FILE).decode('ascii').strip()
        if not re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', value):
            raise ValueError('invalid boot ID')
        if state['boot_id'] is not None and value != state['boot_id']:
            raise ValueError('boot changed')
        state['boot_id'] = value
        journal.save(state)

    try:
        devices = step('enumerate')
        rows = [line.split() for line in devices.decode('ascii').splitlines()
                if line.strip() and not line.startswith('List of devices')]
        if len(rows) != 1 or rows[0][:2] != [transport.serial, 'device']:
            raise ValueError('not exactly the selected ready device')
        if not step('root-id', 'id').startswith(b'uid=0('):
            raise ValueError('existing su root not confirmed; no fallback')
        boot_checkpoint('boot-before')
        if step('kernel-release', 'uname -r').strip() != RELEASE.encode():
            raise ValueError('kernel release mismatch')
        for path, expected in (('/proc/config.gz', CONFIG_GZ), ('/sys/firmware/fdt', DTB_HASH)):
            fields = step('anchor-' + path.rsplit('/', 1)[1], 'sha256sum ' + path).split()
            if fields != [expected.encode(), path.encode()]:
                raise ValueError('runtime config/DT anchor mismatch')
        absent()
        state['status'] = 'transfer'
        if step('create-directory', 'umask 077; mkdir -m 700 ' + directory):
            raise ValueError('unexpected mkdir output')
        state['directory_created'] = True
        identity = step('directory-identity', 'test ! -L ' + directory +
                        ' && stat -c %d:%i:%u:%a ' + directory).decode('ascii').strip()
        if not re.fullmatch(r'[0-9]+:[1-9][0-9]*:0:700', identity):
            raise ValueError('directory not root-owned mode 700')
        state['directory_identity'] = identity
        journal.save(state)
        if step('upload-once', 'umask 077; set -C; cat > ' + remote,
                payload=payload, directory_guard=True):
            raise ValueError('unexpected transfer output')
        state['transfer_completed'] = True
        if step('remote-length', 'wc -c < ' + remote, directory_guard=True).strip() != str(MODULE_BYTES).encode():
            raise ValueError('transferred length mismatch')
        if step('remote-hash', 'sha256sum ' + remote, directory_guard=True).split() != [
                MODULE_HASH.encode(), remote.encode()]:
            raise ValueError('transferred hash mismatch')
        absent()
        boot_checkpoint('boot-pre-insert')
        state['status'] = 'insertion'
        state['insertion_attempts'] = 1
        journal.save(state)
        step('insert-once', 'insmod ' + remote + ' run_once=1 attempt=' + attempt,
             directory_guard=True)
        data = step('read-report', 'head -c 1025 ' + SYSFS + '/report')
        parsed = parse_report(data, attempt)
        state['report'] = parsed
        state['report_sha256'] = digest(data)
        state['allocation_pair_observed'] = parsed['outcome'] == 'pair-observed'
        journal.save(state)
        if not parsed['cleanup_safe']:
            raise RuntimeError('residual handles/self-reference; do not unload/read/release again')
        boot_checkpoint('boot-pre-remove')
        first = 'schema=1 attempt=' + attempt + ' ' + REPORT_GEOMETRY
        action = ('test "$(head -n 1 ' + SYSFS + '/report)" = ' + shlex.quote(first) +
                  ' && test "$(sha256sum ' + SYSFS + '/report)" = ' +
                  shlex.quote(digest(data) + '  ' + SYSFS + '/report') +
                  ' && test "$(cat /sys/module/' + NAME + '/refcnt)" = 0 && rmmod ' + NAME)
        state['removal_attempts'] = 1
        journal.save(state)
        step('remove-once', action)
        absent()
        state['module_absence_confirmed'] = True
        if step('remove-owned-file',
                'test ! -L ' + remote + ' && test "$(sha256sum ' + remote + ')" = ' +
                shlex.quote(MODULE_HASH + '  ' + remote) + ' && rm -- ' + remote,
                directory_guard=True):
            raise ValueError('unexpected file removal output')
        step('remove-owned-directory', 'rmdir -- ' + directory, directory_guard=True)
        state['temporary_cleanup_confirmed'] = True
        boot_checkpoint('boot-after')
        state['status'] = 'completed'
        journal.save(state)
        return state
    except BaseException as error:
        state['status'] = 'stopped'
        state['error'] = type(error).__name__ + ': ' + str(error)
        state['further_device_actions_frozen'] = True
        if not journal.broken:
            journal.save(state)
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute-one-trial', action='store_true')
    parser.add_argument('--serial')
    parser.add_argument('--adb', default='/usr/bin/adb')
    args = parser.parse_args()
    if not args.execute_one_trial or not args.serial:
        parser.exit(2, 'No operation: explicit one-trial consent flag and serial required.\n')
    module = REPO / '.work/cma-small-module-src-01/q3_cma_small.ko'
    run(REPO / 'private-diagnostics/cma-small-live-01',
        REPO / 'private-diagnostics/cma-small-live-authorization-01.json',
        module.read_bytes(), AdbTransport(args.adb, args.serial), consent=True)
