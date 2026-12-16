#!/usr/bin/env python3
"""Read-only collector fixtures and every-step freeze; never calls real ADB."""
import base64
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import tempfile

here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('chunk_collector_test', here / 'collector.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
raw = (struct.pack('>10I', 0xd00dfeed, 72, 56, 72, 40, 17, 16, 0, 0, 16) +
       bytes(16) + struct.pack('>I', 1) + bytes(4) + struct.pack('>II', 2, 9))
blob = m.fdt.rewrite(raw, {('/', 'fixture'): b'x' * 20000})
BOOT = '12345678-1234-1234-1234-123456789abc'


class Fake:
    serial = 'HOST-FIXTURE'

    def __init__(self, fault=None, timeout=None):
        self.fault, self.timeout, self.calls = fault, timeout, []

    def enumerate(self):
        self.calls.append('enumerate')
        if self.timeout == 1:
            raise subprocess.TimeoutExpired('fake', 15)
        return subprocess.CompletedProcess([], 0, b'List of devices attached\nHOST-FIXTURE device\n', b'')

    def remote(self, command, token, payload, label):
        assert payload is None and ' > ' not in command
        assert not any(x in command for x in ('insmod', 'rmmod', 'reboot', 'rm --', 'mkdir'))
        self.calls.append(label)
        if label != 'boot-before':
            assert 'test "$(cat /proc/sys/kernel/random/boot_id)" = ' + BOOT in command
        if self.timeout == len(self.calls):
            raise subprocess.TimeoutExpired('fake', 15, output=b'partial')
        data, code = b'', 0
        if label.startswith('boot-'):
            data = (('22345678-1234-1234-1234-123456789abc' if self.fault == label else BOOT) + '\n').encode()
        elif label.startswith('chunk-'):
            index = int(label.split('-')[1])
            assert f'bs=4096 skip={index * 4} count=4' in command
            part = blob[index * m.CHUNK:(index + 1) * m.CHUNK]
            if self.fault == label:
                part = part[:-1]
            data = base64.encodebytes(part)
        elif label == 'whole-dtb-hash':
            data = ((('0' * 64 if self.fault == label else m.support.digest(blob)) +
                     '  /sys/firmware/fdt\n').encode())
        else:
            raise AssertionError(label)
        if self.fault == 'remote-error' and label == 'chunk-00':
            data, code = b'', 125
        frame = b'\nERIS_CMA_DONE ' + token.encode() + b' ' + str(code).encode() + b'\n'
        if self.fault == 'transport-255' and label == 'chunk-00':
            return subprocess.CompletedProcess([], 255, data[:100], b'')
        if self.fault == 'missing-frame' and label == 'chunk-01':
            frame = b''
        return subprocess.CompletedProcess([], 0, data + frame, b'')


def rejected(function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except (RuntimeError, ValueError, OSError):
        return
    raise AssertionError('unsafe state accepted')


for data in (b'', b'!!!!', b'eA== ', b'eA===', base64.b64encode(b'x' * (m.CHUNK + 1))):
    rejected(m.decode_chunk, data)
with tempfile.TemporaryDirectory(prefix='dt-chunks-', dir='/tmp/opencode') as tmp:
    root = Path(tmp)
    fake = Fake()
    state = m.run(root / 'good', root / 'guard', fake, consent=True)
    assert state['status'] == 'captured' and state['chunk_count'] == 2
    assert (root / 'good/live.dtb').read_bytes() == blob
    sequence = fake.calls[:]
    assert len(sequence) == 6 and state['allocations'] == state['device_writes'] == 0
    untouched = Fake()
    rejected(m.run, root / 'other', root / 'guard', untouched, consent=True)
    assert not untouched.calls
    for i, fault in enumerate(('chunk-00', 'chunk-01', 'whole-dtb-hash', 'boot-after',
                               'transport-255', 'missing-frame', 'remote-error')):
        f = Fake(fault=fault)
        out = root / f'bad-{i}'
        rejected(m.run, out, root / f'bad-guard-{i}', f, consent=True)
        assert json.loads((out / 'operation.json').read_text())['further_device_actions_frozen']
        assert not (out / 'live.dtb').exists()
        expected_last = {'transport-255': 'chunk-00', 'missing-frame': 'chunk-01',
                         'remote-error': 'chunk-00'}.get(fault, fault)
        assert f.calls[-1] == expected_last
        if fault == 'transport-255':
            assert json.loads((out / 'operation.json').read_text())['events'][-1]['transport_returncode'] == 255
    for i in range(len(sequence)):
        f = Fake(timeout=i + 1)
        out = root / f'timeout-{i}'
        rejected(m.run, out, root / f'timeout-guard-{i}', f, consent=True)
        assert f.calls == sequence[:i + 1]
        assert not (out / 'live.dtb').exists()
    class CaptureFailure(m.support.Journal):
        def capture(self, index, stdout, stderr):
            if index == 3:
                self.broken = True
                raise OSError('simulated durable capture failure')
            super().capture(index, stdout, stderr)
    f = Fake()
    rejected(m.run, root / 'capture-failure', root / 'capture-failure-guard', f,
             consent=True, journal_factory=CaptureFailure)
    assert f.calls == sequence[:3]
    pending = json.loads((root / 'capture-failure/operation.json').read_text())['events'][-1]
    assert pending['completion'] == 'pending' and pending['transport_returncode'] == 0
    f = Fake()
    rejected(m.run, root / 'no-consent', root / 'no-consent-guard', f)
    assert not f.calls
res = subprocess.run(['python3', str(here / 'collector.py')], capture_output=True)
assert res.returncode == 2 and b'No operation' in res.stderr
print('PASS chunked DT collector: 16KiB/no retry, full hash and boot checks, strict base64, '
      'partial/255/frame errors, consumed guard and every-step timeout freeze; fake ADB only')
