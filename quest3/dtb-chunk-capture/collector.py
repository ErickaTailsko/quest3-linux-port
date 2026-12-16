#!/usr/bin/env python3
"""Bounded read-only FDT collection, one request per 16 KiB chunk, no retries."""
import argparse
import base64
import binascii
import importlib.util
import json
from pathlib import Path
import re
import shlex
import struct
import uuid

REPO = Path(__file__).resolve().parents[2]
CHUNK = 16384
MAX_DTB = 1048576
MAX_WIRE_TOTAL = 1572864
spec = importlib.util.spec_from_file_location(
    'chunk_capture_transport', REPO / 'quest3/cma-small-allocation/runner.py')
support = importlib.util.module_from_spec(spec)
spec.loader.exec_module(support)
spec = importlib.util.spec_from_file_location(
    'chunk_capture_fdt', REPO / 'quest3/layout-review/fdtcheck.py')
fdt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fdt)


def decode_chunk(data):
    # Android base64 may wrap at 76 columns; no ignored arbitrary whitespace.
    if not isinstance(data, bytes) or len(data) > 23000:
        raise ValueError('chunk encoded size/type')
    compact = data.replace(b'\n', b'')
    try:
        result = base64.b64decode(compact, validate=True)
    except binascii.Error as error:
        raise ValueError('malformed base64') from error
    if not result or len(result) > CHUNK or base64.b64encode(result) != compact:
        raise ValueError('empty/oversized/noncanonical chunk')
    return result


def run(out, guard, transport, *, consent=False, journal_factory=support.Journal):
    if consent is not True or out.exists() or out.is_symlink():
        raise ValueError('explicit read-only consent and new output directory required')
    state = dict(scope='read-only FDT, <1MiB, <=64 fixed 16KiB requests, base64, no retry',
                 status='collecting', events=[], boot_id=None, wire_bytes=0,
                 module_operations=0, allocations=0, device_writes=0)
    support.write_new(guard, (json.dumps(dict(scope=state['scope'], out=str(out),
                                             consumed=True)) + '\n').encode())
    journal = journal_factory(out, state)

    def step(label, action=None):
        if journal.broken or state['status'] == 'stopped':
            raise RuntimeError('frozen')
        token = uuid.uuid4().hex
        command = action
        if action is not None and state['boot_id']:
            command = ('test "$(cat /proc/sys/kernel/random/boot_id)" = ' +
                       shlex.quote(state['boot_id']) + ' || exit 125\n' + action)
        event = dict(label=label, command=command, token=token, completion='pending')
        state['events'].append(event)
        journal.save(state)
        try:
            res = (transport.enumerate() if action is None else
                   transport.remote(command, token, None, label))
        except support.subprocess.TimeoutExpired as error:
            event.update(completion='unknown-timeout')
            journal.save(state)
            journal.capture(len(state['events']), error.stdout or b'', error.stderr or b'')
            raise RuntimeError('timeout; no further device commands') from error
        event.update(transport_returncode=res.returncode, raw_stdout_bytes=len(res.stdout),
                     raw_stderr_bytes=len(res.stderr), raw_stdout_sha256=support.digest(res.stdout),
                     raw_stderr_sha256=support.digest(res.stderr))
        journal.save(state)
        journal.capture(len(state['events']), res.stdout[:24000], res.stderr[:4096])
        state['wire_bytes'] += len(res.stdout) + len(res.stderr)
        if (res.returncode or len(res.stdout) > 24000 or res.stderr or
                state['wire_bytes'] > MAX_WIRE_TOTAL):
            event['completion'] = 'unknown-transport'
            raise RuntimeError('transport/output rejected; no further device commands')
        data, code = (res.stdout, 0) if action is None else support.completion.parse(res.stdout, token)
        event.update(completion='known', returncode=code, stdout_sha256=support.digest(data))
        journal.save(state)
        if code:
            raise RuntimeError('remote guard/command rejected')
        return data

    try:
        rows = [line.split() for line in step('enumerate').decode('ascii').splitlines()
                if line.strip() and not line.startswith('List of devices')]
        if len(rows) != 1 or rows[0][:2] != [transport.serial, 'device']:
            raise ValueError('not exactly the selected ready device')
        boot = step('boot-before', 'cat /proc/sys/kernel/random/boot_id').decode('ascii').strip()
        if not re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', boot):
            raise ValueError('invalid boot ID')
        state['boot_id'] = boot
        journal.save(state)
        chunks, total = [], None
        for index in range(MAX_DTB // CHUNK):
            # Stock kernfs caps each binary-file read to one 4 KiB page.
            # Four 4 KiB records avoid dd count=1 mistaking a short read for
            # the requested 16 KiB record; no unverified iflag option needed.
            command = ('dd if=/sys/firmware/fdt bs=4096 skip=' + str(index * 4) +
                       ' count=4 2>/dev/null | base64')
            chunk = decode_chunk(step(f'chunk-{index:02d}', command))
            if index == 0:
                if len(chunk) < 40:
                    raise ValueError('short FDT header')
                magic, total = struct.unpack_from('>II', chunk)
                if magic != 0xd00dfeed or not 40 <= total < MAX_DTB:
                    raise ValueError('invalid/unsupported FDT total')
            if len(chunk) != min(CHUNK, total - index * CHUNK):
                raise ValueError('chunk length inconsistent with total')
            support.write_new(out / f'chunk-{index:02d}.bin', chunk)
            chunks.append(chunk)
            if (index + 1) * CHUNK >= total:
                break
        blob = b''.join(chunks)
        if len(blob) != total:
            raise ValueError('incomplete FDT')
        nodes, _, _ = fdt.read(blob)
        remote_hash = step('whole-dtb-hash', 'sha256sum /sys/firmware/fdt').split()
        digest = support.digest(blob)
        if remote_hash != [digest.encode(), b'/sys/firmware/fdt']:
            raise ValueError('assembled FDT differs from whole-file hash')
        after = step('boot-after', 'cat /proc/sys/kernel/random/boot_id').decode('ascii').strip()
        if after != boot:
            raise ValueError('boot changed')
        support.write_new(out / 'live.dtb', blob)
        state.update(status='captured', dtb_sha256=digest, dtb_bytes=len(blob),
                     chunk_count=len(chunks), node_count=len(nodes), boot_after=after,
                     boot_stable_at_checkpoints=True, continuous_lifetime_proven=False)
        journal.save(state)
        return state
    except BaseException as error:
        state.update(status='stopped', error=type(error).__name__ + ': ' + str(error),
                     further_device_actions_frozen=True)
        if not journal.broken:
            journal.save(state)
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture-read-only', action='store_true')
    parser.add_argument('--serial')
    parser.add_argument('--out', type=Path)
    parser.add_argument('--guard', type=Path)
    args = parser.parse_args()
    if not args.capture_read_only or not all((args.serial, args.out, args.guard)):
        parser.exit(2, 'No operation: explicit read-only flag, serial and new out/guard required.\n')
    state = run(args.out, args.guard, support.AdbTransport('/usr/bin/adb', args.serial), consent=True)
    print(json.dumps({k: state[k] for k in ('status', 'dtb_bytes', 'dtb_sha256', 'chunk_count')}, indent=2))
