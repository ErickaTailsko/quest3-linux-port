"""Compare two QEMU MTE modes with one kernel and one synthetic initramfs."""
import argparse
import json
import os
from pathlib import Path

import receipt
import run
import views


def verify(data, mode):
    expected = {'off': b'hwcap=0 protect=EINVAL tagged=0 rw=3 ro=3 exec=0',
                'on': b'hwcap=1 protect=ok tagged=6 rw=3 ro=3 exec=0'}
    samples = [line.split(b'vm-attrs: ', 1)[1] for line in data.splitlines()
               if b'vm-attrs: ' in line]
    if samples != [expected[mode]]:
        raise ValueError('unexpected mapping evidence')
    return samples[0].decode()


def compare(out):
    run.verify_config()
    out.mkdir(mode=0o700)
    archive = run.prepare(out, views=True, attributes=True)
    images = {f: run.digest(f) for f in (run.IMAGE, archive)}
    reports = {}
    for mode in ('off', 'on'):
        folder = out / mode
        folder.mkdir()
        serial = run.run(folder, archive, mte=mode)
        if any(run.digest(f) != sha for f, sha in images.items()):
            raise ValueError('changed VM inputs')
        result = run.verify(serial)
        data = receipt.decode(serial, result, run.RELEASE)
        (folder / 'received.log').write_bytes(data)
        result.update(attributes=verify(data, mode), synthetic_views=views.verify(data),
                      serial_sha256=run.digest(folder / 'serial.log'))
        reports[mode] = result
    if reports['on']['synthetic_views'] != reports['off']['synthetic_views']:
        raise ValueError('changed shared data')
    reports.update(image_sha256=images[run.IMAGE], initrd_sha256=images[archive],
                   physical_attributes_verified=False)
    (out / 'result.json').write_text(json.dumps(reports, indent=2) + '\n')
    return reports


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    os.umask(0o077)
    result = compare(parser.parse_args().out.resolve())
    for mode in ('off', 'on'):
        print(mode, result[mode]['attributes'], result[mode]['log_bytes'])
