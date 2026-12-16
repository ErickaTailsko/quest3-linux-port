#!/usr/bin/env python3
"""Buddy policy with the shared fake-ADB transaction/freeze fixture, no device."""
import ast
import importlib.util
import json
from pathlib import Path
import re
import shlex
import subprocess
import tempfile

here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('buddy_trial_runner', here / 'runner.py')
policy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(policy)
m = policy.load_engine()
anchor = json.loads((here / 'dtb-anchor-review.json').read_text())
assert m.DTB_HASH == anchor['current_raw_dtb_sha256']
assert anchor['exact_hash_required'] and not anchor['runtime_normalization_enabled']
payload = b'host fixture, never a real module'
m.MODULE_HASH, m.MODULE_BYTES = m.digest(payload), len(payload)
BOOT = '12345678-1234-1234-1234-123456789abc'
OTHER_BOOT = '22345678-1234-1234-1234-123456789abc'
TOKEN = 'a' * 32


def report(attempt, outcome='pair-observed'):
    values = dict(attempted=1, error=0, contiguous=1, released=1,
                  phase=2, held_blocks=0, pinned=0, elapsed_ns=10)
    if outcome == 'release-failed-retained':
        values.update(error=-16, contiguous=0, released=0, phase=4, held_blocks=2, pinned=1)
    elif outcome != 'pair-observed':
        values.update(error={'allocation-refused': -12, 'pin-refused': -19,
                             'noncontiguous-released': -28, 'geometry-released': -34}[outcome],
                      contiguous=0, released=0, phase=3)
    return (f'schema=1 attempt={attempt} {policy.GEOMETRY}\n' +
            ' '.join(f'{k}={v}' for k, v in values.items()) + '\n' +
            'payload_access=0 hard_deadline_proven=0 dma_safety_proven=0 '
            'cache_publication_proven=0 boot_ready=0\n').encode()


def rejected(function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except (ValueError, RuntimeError, OSError):
        return
    raise AssertionError('unsafe state accepted')


for outcome in ('pair-observed', 'allocation-refused', 'pin-refused',
                'noncontiguous-released', 'geometry-released', 'release-failed-retained'):
    result = m.parse_report(report(TOKEN, outcome), TOKEN)
    assert result['cleanup_safe'] == (outcome != 'release-failed-retained')
    assert result['outcome'] == ('uncertain-retained' if outcome == 'release-failed-retained'
                                 else outcome)
good = report(TOKEN)
for bad in (b'', good + b'junk', good.replace(TOKEN.encode(), b'b' * 32),
            good.replace(b'blocks=7 block_order=10', b'blocks=8 block_order=10'),
            good.replace(b'bytes=29360128', b'bytes=33554432'),
            good.replace(b'held_blocks=0', b'held_blocks=1'),
            good.replace(b'pinned=0', b'pinned=1'),
            good.replace(b'released=1', b'released=0'),
            good.replace(b'error=0', b'error=-12'),
            good.replace(b'phase=2', b'phase=3'),
            good.replace(b'elapsed_ns=10', b'elapsed_ns=18446744073709551616'),
            good.replace(b'boot_ready=0', b'boot_ready=1'),
            report(TOKEN, 'noncontiguous-released').replace(b'pinned=0', b'pinned=1'),
            report(TOKEN, 'release-failed-retained').replace(b'held_blocks=2', b'held_blocks=1'),
            report(TOKEN, 'release-failed-retained').replace(b'contiguous=0', b'contiguous=1')):
    rejected(m.parse_report, bad, TOKEN)

# Reuse only the fake transport class, not the old report/parser or real adapter.
fixture_path = here.parent / 'cma-small-allocation/test-runner.py'
fixture = fixture_path.read_text()
node = next(n for n in ast.parse(fixture).body if isinstance(n, ast.ClassDef) and n.name == 'FakeAdb')
fake_source = ast.get_source_segment(fixture, node)
assert 'eris-cma-small-' in fake_source and "b'held=0'" in fake_source
fake_source = fake_source.replace('eris-cma-small-', 'eris-buddy-trial-')
fake_source = fake_source.replace("b'held=0'", "b'held_blocks=0'").replace("b'held=1'", "b'held_blocks=1'")
exec(compile(fake_source, str(fixture_path) + ':buddy-fixture', 'exec'), globals())

with tempfile.TemporaryDirectory(prefix='buddy-runner-', dir='/tmp/opencode') as tmp:
    root = Path(tmp)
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
    assert result['module_absence_confirmed'] and result['temporary_cleanup_confirmed']
    assert not result['boot_ready'] and fake.unloads == 1 and not fake.loaded
    all_steps = fake.calls[:]
    rejected(execute)
    untouched = FakeAdb()
    rejected(m.run, root / 'fresh-after-consumed', guard, payload, untouched, consent=True)
    assert not untouched.calls
    for outcome in ('allocation-refused', 'pin-refused', 'noncontiguous-released', 'geometry-released'):
        fake = FakeAdb(outcome=outcome)
        _, _, execute = trial(fake)
        result = execute()
        assert not result['allocation_pair_observed'] and fake.unloads == 1 and not fake.loaded
    fake = FakeAdb(outcome='release-failed-retained')
    out, _, execute = trial(fake)
    rejected(execute)
    assert fake.calls[-1] == 'read-report' and fake.loaded and not fake.unloads
    for fault in ('multiple', 'not-root', 'kernel-release', 'anchor-config.gz', 'anchor-fdt',
                  'preexisting', 'directory-identity', 'remote-length', 'remote-hash',
                  'boot-pre-insert', 'insert-once', 'read-report', 'missing-frame',
                  'foreign-frame', 'duplicate-frame', 'transport-failure', 'oversized'):
        fake = FakeAdb(fault=fault)
        out, _, execute = trial(fake)
        rejected(execute)
        assert 'remove-once' not in fake.calls and fake.calls.count('insert-once') <= 1
        assert json.loads((out / 'operation.json').read_text())['further_device_actions_frozen']
    for old_hash in (anchor['previous_raw_dtb_sha256'],
                     '94146e12b63c956f21c66601eac354044702d0d520e25d93f693e6088ea64741'):
        class OldDtb(FakeAdb):
            def remote(self, command, token, data, label):
                res = super().remote(command, token, data, label)
                if label == 'anchor-fdt':
                    res.stdout = res.stdout.replace(m.DTB_HASH.encode(), old_hash.encode())
                return res
        fake = OldDtb()
        _, _, execute = trial(fake)
        rejected(execute)
        assert fake.calls[-1] == 'anchor-fdt' and not fake.directory and not fake.loaded
    fake = FakeAdb(fault='remove-once')
    _, _, execute = trial(fake)
    rejected(execute)
    assert fake.calls[-1] == 'remove-once' and fake.loaded and fake.unloads == 1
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
    assert fake.calls[-1] == 'insert-once' and fake.loaded and not fake.unloads
    assert json.loads((out / 'operation.json').read_text())['events'][-1]['completion'] == 'pending'
    for consent, data in ((False, payload), (True, b'wrong')):
        fake = FakeAdb()
        _, guard, execute = trial(fake, consent=consent, data=data)
        rejected(execute)
        assert not fake.calls and not guard.exists()

res = subprocess.run(['python3', str(here / 'runner.py')], capture_output=True)
assert res.returncode == 2 and b'No operation' in res.stderr
assert 'EXPECTED_MODULE = None' in (here.parents[1] / 'quest3/cma-identity-query/controller.py').read_text()
print('PASS buddy runner: strict seven-block report/anchors, fake foreground load/release/unload, '
      'old DT rejection, one-use guard, every-step timeout and journal/capture freeze; no real ADB')
