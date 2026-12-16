#!/usr/bin/env python3
"""Strict offline size-only delta and artifact checks; never authorizes boot."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shlex

REPO = Path(__file__).resolve().parents[1]
BASELINE_HASH = '8ded98e4406cb925afd6bcc2a606d36ba31fa1cd9173259a1c3b02ea3d141206'
ALLOWED_DELTA = {
    'CONFIG_CC_OPTIMIZE_FOR_PERFORMANCE': ('y', 'n'),
    'CONFIG_CC_OPTIMIZE_FOR_SIZE': ('n', 'y'),
}
COMMANDS = (
    'drivers/mailbox/.msm_qmp.o.cmd',
    'drivers/soc/qcom/.qcom_aoss.o.cmd',
    'drivers/firmware/.qcom_scm.o.cmd',
    'drivers/firmware/.qcom_scm-smc.o.cmd',
    'drivers/usb/dwc3/.core.o.cmd',
    'drivers/usb/dwc3/.dwc3-msm-core.o.cmd',
    'drivers/usb/dwc3/.dwc3-msm-ops.o.cmd',
    'drivers/usb/gadget/function/.f_ecm.o.cmd',
    'fs/pstore/.ram.o.cmd',
)
FLAGS = {
    '-Os', '-flto', '-fsanitize=cfi', '-fsanitize-cfi-cross-dso',
    '-fsanitize=shadow-call-stack', '-ffixed-x18',
    '-fstack-protector-strong', '-mbranch-protection=pac-ret+leaf+bti',
    '--target=aarch64-linux-gnu',
}
# Kbuild's reviewed cross-DSO CFI mode, not -fno-sanitize=cfi.
# Makefile:1008-1009; exact spellings only, confirmed in trim3 commands.
CFI_MODE_FLAGS = {'-fno-sanitize-cfi-canonical-jump-tables', '-fno-sanitize-blacklist'}
spec = importlib.util.spec_from_file_location(
    'trim4_base_checks', Path(__file__).with_name('verify-qmp-candidate.py'))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)


def settings(text):
    result = {}
    for line in text.splitlines():
        enabled = re.fullmatch(r'(CONFIG_\w+)=(.+)', line)
        disabled = re.fullmatch(r'# (CONFIG_\w+) is not set', line)
        if enabled or disabled:
            key, value = enabled.groups() if enabled else (disabled[1], 'n')
            if key in result:
                raise ValueError('duplicate config key: ' + key)
            result[key] = value
    return result


def check_delta(baseline, candidate):
    old, new = settings(baseline), settings(candidate)
    # Require the same key set too: an omitted protection is not silently n.
    if old.keys() != new.keys():
        raise ValueError('configuration key inventory changed')
    delta = {key: (old[key], new[key]) for key in old if old[key] != new[key]}
    if delta != ALLOWED_DELTA:
        raise ValueError('not the exact size-only config delta')
    return delta


def check_command(text):
    tokens = shlex.split(text.splitlines()[0].split(':=', 1)[1])
    if not FLAGS <= set(tokens):
        raise ValueError('missing optimization/protection flags')
    if [t for t in tokens if re.fullmatch(r'-O(?:[0-3sgz]|fast)', t)] != ['-Os']:
        raise ValueError('conflicting optimization')
    for prefix, expected in (
            ('-mbranch-protection=', '-mbranch-protection=pac-ret+leaf+bti'),
            ('--target=', '--target=aarch64-linux-gnu'),
            ('-flto', '-flto')):
        if [t for t in tokens if t.startswith(prefix)] != [expected]:
            raise ValueError('conflicting target/protection/LTO')
    if any(t not in CFI_MODE_FLAGS and t.startswith((
            '-fno-sanitize', '-fno-stack-protector', '-fno-lto',
            '-fsanitize-trap=', '-fsanitize-recover=')) for t in tokens):
        raise ValueError('protection override')
    return sorted(FLAGS)


def verify(out):
    baseline = (REPO / 'quest3/configs/usb-trim3.config').read_bytes()
    if hashlib.sha256(baseline).hexdigest() != BASELINE_HASH:
        raise ValueError('baseline config identity changed')
    delta = check_delta(baseline.decode(), (out / '.config').read_text())
    result = base.verify(out, 'usb-trim4', image_only=True)
    commands = {path: check_command((out / path).read_text()) for path in COMMANDS}
    return dict(result, exact_size_only_delta=delta, checked_provider_commands=commands,
                baseline_config_sha256=BASELINE_HASH, subsystems_removed=False,
                capacity_inferred_from_size=False, performance_validated=False,
                abi_compatibility_with_stock_claimed=False,
                scope='offline config/artifact/selected-command consistency; not full dependency or runtime proof')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.out), indent=2))
    except (OSError, ValueError, IndexError) as error:
        parser.exit(2, str(error) + '\n')
