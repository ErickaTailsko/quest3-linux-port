"""Reassemble the virtual CDC receiver's log from numbered serial lines."""
import hashlib
import re


def decode(serial, report, release):
    length = report['log_bytes']
    if not 4096 <= length <= 1 << 20:
        raise ValueError('invalid receiver length')
    data = bytearray()
    for line in serial.splitlines():
        if not line.startswith(b'vm-rx:'):
            continue
        match = re.fullmatch(rb'vm-rx:([0-9a-f]{8}):([0-9a-f]{2,128})', line)
        if not match or int(match[1], 16) != len(data):
            raise ValueError('invalid receiver offset or formatting')
        chunk = bytes.fromhex(match[2].decode('ascii'))
        if not chunk or len(chunk) != min(64, length - len(data)):
            raise ValueError('unexpected receiver chunk length')
        data.extend(chunk)
    if len(data) != length or hashlib.sha256(data).hexdigest() != report['log_sha256']:
        raise ValueError('receiver size or digest mismatch')
    if b'Linux version ' + release.encode() not in data or b'cdc_ether' not in data:
        raise ValueError('missing guest log markers')
    return bytes(data)
