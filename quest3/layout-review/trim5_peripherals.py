"""Pinned offline USB and watchdog review. No device files or hardware I/O."""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import subprocess

from trim5_dependencies import available, cells, handle_index
import trim5_inventory

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / '.work/usb-trim5-build-out'
USB = '/soc/ssusb@a600000'
WDT = b'qcom,gh-watchdog'
WIDTH = {'clocks': '#clock-cells', 'resets': '#reset-cells', 'iommus': '#iommu-cells',
         'interconnects': '#interconnect-cells', 'interrupts-extended': '#interrupt-cells',
         'usb-phy': None, 'USB3_GDSC-supply': None}


def graph(tree):
    handles = handle_index(tree)
    watchdog, = [k for k, p in tree.items() if WDT in p.get('compatible', b'').split(b'\0')]
    if not available(tree, watchdog) or not available(tree, USB):
        raise ValueError('disabled root')
    edges = []
    for source, props in sorted(tree.items()):
        if source not in (USB, watchdog) and not source.startswith(USB + '/'):
            continue
        for key, width in WIDTH.items():
            if key not in props:
                continue
            words = cells(props[key])
            while words:
                target = handles.get(words[0])
                if not target:
                    raise ValueError('missing provider')
                count = 0
                if width:
                    count, = cells(tree[target].get(width))
                if len(words) <= count:
                    raise ValueError('short provider specifier')
                edges.append((source, key, target, words[1:count+1]))
                words = words[count+1:]
        if 'interrupts' in props:
            parent = source
            while 'interrupt-parent' not in tree[parent]:
                if parent == '/':
                    raise ValueError('missing interrupt parent')
                parent = parent.rsplit('/', 1)[0] or '/'
            ref, = cells(tree[parent]['interrupt-parent'])
            target = handles.get(ref)
            if not target:
                raise ValueError('missing interrupt provider')
            count, = cells(tree[target].get('#interrupt-cells'))
            words = cells(props['interrupts'])
            if not count or len(words) % count:
                raise ValueError('bad interrupt width')
            for i in range(0, len(words), count):
                edges.append((source, 'interrupts', target, words[i:i+count]))
    if any(not available(tree, s) or not available(tree, t) for s, _, t, _ in edges):
        raise ValueError('disabled endpoint')
    return watchdog, edges


def watchdog_route(tree, watchdog, edges):
    parent = watchdog.rsplit('/', 1)[0] or '/'
    compatible = tree[parent].get('compatible', b'').split(b'\0')
    if (parent.count('/') != 1 or b'qcom,gunyah-hypervisor' not in compatible
            or b'simple-bus' not in compatible or not available(tree, watchdog)):
        raise ValueError('unexpected Gunyah platform bus')
    irq, = [(key, target, spec) for src, key, target, spec in edges if src == watchdog]
    key, target, spec = irq
    provider = tree[target]
    if (key != 'interrupts' or len(spec) != 3 or not available(tree, target)
            or provider.get('interrupt-controller') != b''
            or b'arm,gic-v3' not in provider.get('compatible', b'').split(b'\0')):
        raise ValueError('unexpected watchdog interrupt route')
    return parent, target, spec


def checked(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('unexpected artifact')
    return data


def audit():
    before, after = trim5_inventory.archived_trees()
    trim5_inventory.review(before, after)
    watchdog, edges = graph(after)
    if ((watchdog, edges) != graph(before) or before[watchdog] != after[watchdog]
            or watchdog_route(before, watchdog, edges) != watchdog_route(after, watchdog, edges)):
        raise ValueError('changed peripheral references')
    usb = [(s, k, t) for s, k, t, _ in edges if s != watchdog]
    participants = {p for s, _, t in usb for p in (s, t)}
    if any(before[p].get('compatible') != after[p].get('compatible') for p in participants):
        raise ValueError('changed USB compatible')
    image = checked(BUILD / 'arch/arm64/boot/Image',
                    'eb451e39efe78901cbb6074e3f7e9c676ce167d0642189bd423daf75ff6d786f')
    compats = {after[p]['compatible'].split(b'\0')[0] for p in participants}
    if any(not c or c + b'\0' not in image for c in compats):
        raise ValueError('missing USB compatibility string')
    stock = checked(ROOT / 'quest3/configs/stock-device.config',
                    'fa0342f1b1dc12d2a723ecb1e390877b31f729480ad8328a89c1b5ae6b1f9a99')
    trim = checked(BUILD / '.config',
                   '837d3180318f588ee6abb08dee4685ccc3c00d06403a44dbdbd4071f6121ecf0')
    options = {b'CONFIG_GH_VIRT_WATCHDOG=m', b'CONFIG_QCOM_SOC_WATCHDOG=m', b'CONFIG_QCOM_WDT_CORE=m',
               b'CONFIG_SOFT_WATCHDOG=y', b'# CONFIG_WATCHDOG_SYSFS is not set'}
    if not all(options.issubset(cfg.splitlines()) for cfg in (stock, trim)):
        raise ValueError('changed watchdog profile')
    if not {b'CONFIG_OF=y', b'CONFIG_OF_IRQ=y', b'CONFIG_IRQ_DOMAIN=y',
            b'CONFIG_ARM_GIC_V3=y', b'CONFIG_GUNYAH_DRIVERS=y'}.issubset(trim.splitlines()):
        raise ValueError('missing trim5 platform support')
    builtin = checked(BUILD / 'modules.builtin',
                      'd58bbf16370fa1ff0959982cbe453ebcd1cdad5d7978725f8ebc88b40e47efaa')
    drivers = {Path(line).stem for line in builtin.decode().splitlines()}
    required = {'qcom-pdc', 'gdsc-regulator', 'gcc-anorak', 'arm_smmu', 'phy-msm-ssusb-qmp',
                'phy-msm-snps-hs', 'dwc3', 'dwc3-msm', 'qnoc-anorak'}
    if (not required <= drivers or 'softdog' not in drivers
            or {'gh_virt_wdt', 'qcom_wdt_core', 'qcom_soc_wdt'} & drivers):
        raise ValueError('unexpected built-in inventory')
    archive = checked(ROOT / 'quest3/usb-minimal/quest3-usb2-minimal.cpio.gz',
                      '32dce3695e184dbea3738c0750d76ae211fe19b564cc23e83375cad04d19e34e')
    entries = subprocess.check_output(['cpio', '--quiet', '-it'],
                                      input=gzip.decompress(archive)).splitlines()
    if any(b'.ko' in name for name in entries):
        raise ValueError('unexpected module in initramfs')
    return dict(usb_references=Counter(k for _, k, _ in usb), usb_compatible_strings=len(compats),
                usb_builtin_checks=len(required), watchdog_irq_refs=len(edges)-len(usb),
                gh_watchdog_builtin=False, qcom_wdt_core_builtin=False, qcom_soc_wdt_builtin=False,
                softdog_builtin=True, initramfs_modules=0, watchdog_state_verified=False,
                watchdog_parent_simple_bus=True, watchdog_gicv3_declared=True,
                watchdog_irq_runtime_verified=False,
                physical_usb_verified=False, dma_exclusion_proven=False)


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
