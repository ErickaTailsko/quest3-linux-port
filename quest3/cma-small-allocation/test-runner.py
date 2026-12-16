#!/usr/bin/env python3
"""Exercise the one-shot runner with fake ADB only; never call a real device."""
import importlib.util
import json
from pathlib import Path
import re
import shlex
import subprocess
import tempfile

here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('small_trial', here / 'runner.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
# Test-instance-only artifact. No production source/constant is changed.
payload = b'not a kernel module; host fixture only'
m.MODULE_HASH, m.MODULE_BYTES = m.digest(payload), len(payload)
BOOT = '12345678-1234-1234-1234-123456789abc'
OTHER_BOOT = '22345678-1234-1234-1234-123456789abc'
TOKEN = 'a' * 32
anchor = json.loads((here / 'dtb-anchor-review.json').read_text())
assert m.DTB_HASH == anchor['current_raw_dtb_sha256']
assert anchor['exact_hash_required'] is True and anchor['runtime_normalization_enabled'] is False


def report(attempt, outcome='pair-observed'):
    values = dict(identity=1, error=0, alloc_calls=1, acquired=1, range_valid=1,
                  release_calls=1, release_ok=1, held=0, pinned=0, alloc_ns=10, release_ns=10)
    if outcome == 'allocation-null':
        values.update(acquired=0, range_valid=0, release_calls=0, release_ok=0, release_ns=0)
    elif outcome == 'identity-rejected':
        values.update(identity=0, error=-22, alloc_calls=0, acquired=0, range_valid=0,
                      release_calls=0, release_ok=0, alloc_ns=0, release_ns=0)
    elif outcome == 'pin-rejected':
        values.update(error=-11, alloc_calls=0, acquired=0, range_valid=0,
                      release_calls=0, release_ok=0, alloc_ns=0, release_ns=0)
    elif outcome == 'release-failed-retained':
        values.update(error=-5, release_ok=0, held=1, pinned=1)
    elif outcome == 'invalid-range-released':
        values.update(error=-34, range_valid=0)
    text = f'schema=1 attempt={attempt} bytes=2097152 pages=512 align_order=9\n'
    text += ' '.join(f'{k}={v}' for k, v in values.items()) + '\n'
    text += ('payload_access=0 hard_deadline_proven=0 capacity_32mib_proven=0 '
             'dma_safety_proven=0 cache_publication_proven=0 boot_ready=0\n')
    return text.encode()


def rejected(function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except (ValueError, RuntimeError, OSError):
        return
    raise AssertionError('unsafe input/state accepted')


for outcome in ('pair-observed', 'allocation-null', 'identity-rejected', 'pin-rejected',
                'release-failed-retained', 'invalid-range-released'):
    result = m.parse_report(report(TOKEN, outcome), TOKEN)
    assert result['outcome'] == outcome
    assert result['cleanup_safe'] == (outcome != 'release-failed-retained')
    assert not result['capacity_32mib_proven'] and not result['boot_ready']
good = report(TOKEN)
for data in (b'', good + b'junk', good.replace(TOKEN.encode(), b'b' * 32),
             good.replace(b'pages=512', b'pages=8192'),
             good.replace(b'held=0', b'held=1'), good.replace(b'pinned=0', b'pinned=1'),
             good.replace(b'release_calls=1', b'release_calls=0'),
             good.replace(b'alloc_ns=10', b'alloc_ns=18446744073709551616'),
             good.replace(b'boot_ready=0', b'boot_ready=1'),
             good.replace(b'alloc_calls=1', b'alloc_calls=2'),
             good.replace(b'error=0', b'error=-5'),
             report(TOKEN, 'allocation-null').replace(b'release_calls=0', b'release_calls=1'),
             report(TOKEN, 'identity-rejected').replace(b'alloc_ns=0', b'alloc_ns=1')):
    rejected(m.parse_report, data, TOKEN)


class FakeAdb:
    serial = 'HOST-FIXTURE'

    def __init__(self, *, fault=None, fault_at=None, outcome='pair-observed'):
        self.fault, self.fault_at, self.outcome = fault, fault_at, outcome
        self.calls = []
        self.loaded = False
        self.directory = None
        self.attempt = None
        self.uploaded = None
        self.unloads = 0

    def enumerate(self):
        self.calls.append('enumerate')
        if self.fault_at in ('enumerate', len(self.calls)):
            raise subprocess.TimeoutExpired(['fake-adb'], 15, output=b'partial')
        data = b'List of devices attached\nHOST-FIXTURE device product:synthetic\n'
        if self.fault == 'multiple':
            data += b'OTHER device\n'
        return subprocess.CompletedProcess([], 0, data, b'')

    def remote(self, command, token, data, label):
        self.calls.append(label)
        assert not re.search(r'(?<!&)&(?!&)', command), 'no detached commands'
        assert 'adb root' not in command and 'reboot' not in command and 'rmmod -f' not in command
        if label not in ('root-id', 'boot-before'):
            assert 'test "$(cat ' + m.BOOT_FILE + ')" = ' + BOOT in command
        output, status = b'', 0
        if label == 'root-id':
            output = b'uid=2000(shell)\n' if self.fault == 'not-root' else b'uid=0(root)\n'
        elif label.startswith('boot-'):
            output = (OTHER_BOOT if self.fault == label else BOOT).encode() + b'\n'
        elif label == 'kernel-release':
            output = (b'wrong\n' if self.fault == label else m.RELEASE.encode() + b'\n')
        elif label.startswith('anchor-'):
            path = '/proc/config.gz' if label == 'anchor-config.gz' else '/sys/firmware/fdt'
            expected = m.CONFIG_GZ if path == '/proc/config.gz' else m.DTB_HASH
            output = ((('0' * 64 if self.fault == label else expected) + '  ' + path + '\n').encode())
        elif label == 'module-absent':
            status = 1 if self.fault == 'preexisting' else int(self.loaded)
        elif label == 'create-directory':
            assert self.directory is None
            self.directory = re.search(r'/data/local/tmp/eris-cma-small-([0-9a-f]{32})', command)[0]
            self.attempt = self.directory.rsplit('-', 1)[1]
        elif label == 'directory-identity':
            output = b'1:123:2000:700\n' if self.fault == label else b'1:123:0:700\n'
        elif label == 'upload-once':
            assert self.directory and self.uploaded is None and 'set -C; cat > ' in command
            assert data == payload and 'test "$(stat -c %d:%i:%u:%a ' in command
            self.uploaded = data
        elif label == 'remote-length':
            output = str(len(payload) + int(self.fault == label)).encode() + b'\n'
        elif label == 'remote-hash':
            digest = '0' * 64 if self.fault == label else m.MODULE_HASH
            output = (digest + '  ' + self.directory + '/' + m.NAME + '.ko\n').encode()
        elif label == 'insert-once':
            assert 'run_once=1 attempt=' + self.attempt in command
            assert not self.loaded and self.uploaded == payload
            if self.fault == label:
                status = 1
            else:
                self.loaded = True
        elif label == 'read-report':
            assert self.loaded
            output = report(self.attempt, self.outcome)
            if self.fault == label:
                output = output.replace(b'held=0', b'held=1')
        elif label == 'remove-once':
            assert self.loaded and self.outcome != 'release-failed-retained' and not self.unloads
            assert 'refcnt)' in command and 'sha256sum ' + m.SYSFS + '/report' in command
            self.unloads += 1
            if self.fault == label:
                status = 1
            else:
                self.loaded = False
        elif label == 'remove-owned-file':
            assert not self.loaded and 'rm -- ' in command and 'rm -f' not in command and 'rm -r' not in command
            assert 'test ! -L ' in command and 'sha256sum ' in command
        elif label == 'remove-owned-directory':
            assert not self.loaded and 'rmdir -- ' in command
        else:
            raise AssertionError(label)
        # Simulate loss after the effect: the runner must NOT reconcile or clean.
        if self.fault_at in (label, len(self.calls)):
            raise subprocess.TimeoutExpired(['fake-adb'], 15, output=b'partial')
        frame = b'\nERIS_CMA_DONE ' + token.encode() + b' ' + str(status).encode() + b'\n'
        if self.fault == 'missing-frame' and label == 'insert-once':
            frame = b''
        if self.fault == 'foreign-frame' and label == 'insert-once':
            frame = frame.replace(token.encode(), b'f' * 32)
        if self.fault == 'duplicate-frame' and label == 'insert-once':
            frame += frame
        if self.fault == 'transport-failure' and label == 'insert-once':
            return subprocess.CompletedProcess([], 1, output + frame, b'ADB link error')
        if self.fault == 'oversized' and label == 'insert-once':
            output = b'x' * (m.LIMIT + 1)
        return subprocess.CompletedProcess([], 0, output + frame, b'')


temporary_root = here.parents[1] / 'private-diagnostics/host-test-tmp'
temporary_root.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(prefix='small-runner-', dir=temporary_root) as temporary:
    root = Path(temporary)
    sequence = 0

    def trial(fake, *, consent=True, data=payload, journal_factory=m.Journal):
        global sequence
        sequence += 1
        out, guard = root / str(sequence), root / f'guard-{sequence}.json'
        return out, guard, lambda: m.run(out, guard, data, fake, consent=consent,
                                       journal_factory=journal_factory)

    fake = FakeAdb()
    out, guard, execute = trial(fake)
    result = execute()
    assert result['status'] == 'completed' and result['allocation_pair_observed']
    assert result['expected_dtb_sha256'] == m.DTB_HASH
    assert result['module_absence_confirmed'] and result['temporary_cleanup_confirmed']
    assert fake.unloads == 1 and not fake.loaded
    all_steps = fake.calls[:]
    assert all_steps.count('insert-once') == all_steps.count('remove-once') == 1
    # Both existing output and consumed authorization refuse replay.
    rejected(execute)
    untouched = FakeAdb()
    rejected(m.run, root / 'fresh-after-consumed', guard, payload, untouched, consent=True)
    assert not untouched.calls
    for outcome in ('allocation-null', 'identity-rejected', 'pin-rejected', 'invalid-range-released'):
        fake = FakeAdb(outcome=outcome)
        _, _, execute = trial(fake)
        result = execute()
        assert result['status'] == 'completed' and not result['allocation_pair_observed']
        assert not fake.loaded and fake.unloads == 1
    fake = FakeAdb(outcome='release-failed-retained')
    out, _, execute = trial(fake)
    rejected(execute)
    assert fake.calls[-1] == 'read-report' and fake.loaded and not fake.unloads
    assert json.loads((out / 'operation.json').read_text())['further_device_actions_frozen']
    for fault in ('multiple', 'not-root', 'kernel-release', 'anchor-config.gz', 'anchor-fdt',
                  'preexisting', 'directory-identity', 'remote-length', 'remote-hash',
                  'boot-pre-insert', 'insert-once', 'read-report',
                  'missing-frame', 'foreign-frame', 'duplicate-frame', 'transport-failure', 'oversized'):
        fake = FakeAdb(fault=fault)
        out, _, execute = trial(fake)
        rejected(execute)
        assert 'remove-once' not in fake.calls and fake.calls.count('insert-once') <= 1
        assert json.loads((out / 'operation.json').read_text())['status'] == 'stopped'
    # Old captured hash is NOT silently accepted after rebinding to the new
    # reviewed blob. Hash mismatch must still stop before directory/transfer.
    class OldDtb(FakeAdb):
        def remote(self, command, token, data, label):
            result = super().remote(command, token, data, label)
            if label == 'anchor-fdt':
                result.stdout = result.stdout.replace(m.DTB_HASH.encode(),
                    anchor['previous_raw_dtb_sha256'].encode())
            return result
    fake = OldDtb()
    _, _, execute = trial(fake)
    rejected(execute)
    assert fake.calls[-1] == 'anchor-fdt' and not fake.directory and not fake.loaded
    fake = FakeAdb(fault='remove-once')
    _, _, execute = trial(fake)
    rejected(execute)
    assert fake.calls[-1] == 'remove-once' and fake.loaded and fake.unloads == 1
    # Lose completion at every point, including after successful insertion,
    # removal or file deletion. No reads or cleanup may follow that call.
    for i, label in enumerate(all_steps):
        fake = FakeAdb(fault_at=i + 1)
        out, _, execute = trial(fake)
        rejected(execute)
        assert fake.calls == all_steps[:i + 1] and fake.calls[-1] == label
        assert fake.calls.count('insert-once') <= 1 and fake.calls.count('remove-once') <= 1
        assert json.loads((out / 'operation.json').read_text())['further_device_actions_frozen']
    for fail_on, expected_calls in ((1, 0), (2, 0), (3, 1)):
        class FaultJournal(m.Journal):
            def __init__(self, out, state):
                self.saves = 0
                super().__init__(out, state)

            def save(self, state):
                self.saves += 1
                if self.saves == fail_on:
                    self.broken = True
                    raise OSError('simulated journal failure')
                super().save(state)
        fake = FakeAdb()
        _, _, execute = trial(fake, journal_factory=FaultJournal)
        rejected(execute)
        assert len(fake.calls) == expected_calls
    insert_index = all_steps.index('insert-once') + 1
    class CaptureFailure(m.Journal):
        def capture(self, index, stdout, stderr):
            if index == insert_index:
                self.broken = True
                raise OSError('lost durable reply after insertion')
            super().capture(index, stdout, stderr)
    fake = FakeAdb()
    out, _, execute = trial(fake, journal_factory=CaptureFailure)
    rejected(execute)
    assert fake.loaded and not fake.unloads and fake.calls[-1] == 'insert-once'
    # Prior durable event is still pending; no invented completion after disk failure.
    assert json.loads((out / 'operation.json').read_text())['events'][-1]['completion'] == 'pending'
    for consent, data in ((False, payload), (True, b'wrong')):
        fake = FakeAdb()
        _, guard, execute = trial(fake, consent=consent, data=data)
        rejected(execute)
        assert not fake.calls and not guard.exists()

# Verify real adapter quoting/stdin/timeouts without launching any subprocess.
calls = []
original_run = m.subprocess.run
try:
    def intercepted(argv, **kwargs):
        calls.append((argv, kwargs))
        return subprocess.CompletedProcess(argv, 0, b'', b'')
    m.subprocess.run = intercepted
    adapter = m.AdbTransport('/not-a-real-adb', 'HOST-FIXTURE')
    adapter.remote('id', TOKEN, payload, 'insert-once')
    argv, kwargs = calls[-1]
    assert argv[:5] == ['/not-a-real-adb', '-s', 'HOST-FIXTURE', 'shell', '-T']
    assert shlex.split(argv[5]) == ['su', '-c', m.completion.render('id', TOKEN)]
    assert kwargs['input'] == payload and kwargs['timeout'] == 60
    adapter.enumerate()
    assert calls[-1][0] == ['/not-a-real-adb', 'devices', '-l']
finally:
    m.subprocess.run = original_run
assert 'EXPECTED_MODULE = None' in (here.parents[1] / 'quest3/cma-identity-query/controller.py').read_text()
print('PASS small-CMA runner: strict result parser, one-shot journal/guard, fake root/anchors/transfer/load/unload, timeout at every step and failure freeze; no real ADB')
