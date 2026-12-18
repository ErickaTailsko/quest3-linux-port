"""Synthetic controls for the offline ARM64 version/owner checks."""
import struct

from trim5_watchdog_abi import CORE, providers, validate

kernel = '0x1 module_layout vmlinux EXPORT_SYMBOL\n0x2 versioned vmlinux EXPORT_SYMBOL\n'
modules = f'0x3 qcom_wdt_register {CORE} EXPORT_SYMBOL\n'
exports = providers(kernel, modules)
imports = {'versioned', 'qcom_wdt_register'}
records = b''.join(struct.pack('<Q56s', crc, name.encode()) for name, (crc, _) in exports.items())
assert validate(records, imports, exports, True)['core_records'] == 1
assert validate(records[:128], {'versioned'}, exports, False)['kernel_records'] == 2


def reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('bad ABI evidence accepted')


for invalid in (records[:-1], records[64:], records + records[:64], b'\x02' + records[1:]):
    reject(validate, invalid, imports, exports, True)
reject(validate, records, imports | {'extra'}, exports, True)
reject(validate, records, imports, exports, False)
reject(validate, records, imports, {**exports, 'qcom_wdt_register': (3, 'vmlinux')}, True)
reject(providers, kernel, modules.replace(CORE, 'other'))
reject(providers, kernel, modules + modules)
print('PASS watchdog ABI version and provider checks, nine rejection controls')
