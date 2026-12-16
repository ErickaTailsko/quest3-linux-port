#!/usr/bin/env python3
"""Synthetic buddy ELF mutations; no target or executable kernel fixture."""
import importlib.util
from pathlib import Path
import struct

spec = importlib.util.spec_from_file_location('buddy_elf', Path(__file__).with_name('verify-buddy-trial-module.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
p = m.protection
versions = {name: i for i, name in enumerate(sorted(m.IMPORTS), 1)}
stock = ''.join(f'0x{v:08x}\t{k}\tvmlinux\tEXPORT_SYMBOL_GPL\n' for k, v in versions.items())
metadata = ('name=q3_buddy_trial\0license=GPL\0depends=\0vermagic=' + m.VERMAGIC +
            '\0parmtype=run_once:bool\0parmtype=attempt:string\0').encode()


def fixture(*, omit='', imports=None, info=metadata, bad_marker='', call_kind=283,
            duplicate_call=False, wrong_lifecycle=False, wrong_size=False, duplicate_mapping=False):
    imports = versions if imports is None else imports
    words = lambda values: struct.pack('<' + 'I' * len(values), *values)
    text = bytearray(words(
        [p.PACIASP, p.SCS_PUSH, 0x94000000, 0x94000000, p.SCS_POP, p.AUTIASP, p.RET, 0] +
        [p.PACIASP, p.SCS_PUSH] + [0x94000000] * 4 + [p.SCS_POP, p.AUTIASP, p.RET] +
        [p.PACIASP, p.SCS_PUSH, 0x94000000, p.SCS_POP, p.AUTIASP, p.RET] +
        [p.PACIASP, p.AUTIASP, p.RET] + [p.BTIC, 0x14000000] * 3))
    init = words([p.PACIASP, p.SCS_PUSH, 0x94000000, 0x94000000,
                  p.SCS_POP, p.AUTIASP, p.RET, 0])
    exit_code = words([p.PACIASP, p.SCS_PUSH, 0x94000000, 0x94000000,
                       p.SCS_POP, p.AUTIASP, p.RET])
    if bad_marker == 'pac':
        struct.pack_into('<I', text, 32, 0)
    if bad_marker == 'bti':
        struct.pack_into('<I', text, 104, 0)
    definitions = [
        ('q3_buddy_fit_release', 2, 1, 0, 32), ('q3_buddy_fit_acquire', 2, 1, 32, 36),
        ('report_show', 2, 1, 68, 24), ('__cfi_check', 2, 1, 92, 12),
        ('init_module.cfi_jt', 2, 1, 104, 8), ('report_show.cfi_jt', 2, 1, 112, 8),
        ('cleanup_module.cfi_jt', 2, 1, 120, 8),
        ('init_module', 2, 2, 0, len(init)), ('cleanup_module', 2, 3, 0, len(exit_code)),
        ('allocation', 1, 4, 0, 136 if wrong_size else 144),
        ('report', 1, 4, 144, 1024), ('attempt', 1, 4, 1168, 33),
        ('report_ready', 1, 4, 1201, 1), ('run_once', 1, 4, 1202, 1),
        ('report_kobj', 1, 4, 1208, 8),
        ('__cfi_jt_init_module', 1, 5, 0, 8), ('__cfi_jt_cleanup_module', 1, 5, 8, 8),
        ('__param_run_once', 1, 5, 16, 40), ('__param_attempt', 1, 5, 56, 40)]
    if duplicate_mapping:
        definitions += [('$d.3', 0, 1, 0, 0), ('$d.3', 0, 2, 0, 0)]
    strings, symbols, indices = bytearray(b'\0'), bytearray(24), {}
    for name, kind, section, value, size in [
            (n, 0, 0, 0, 0) for n in sorted(imports) if n != 'module_layout'] + definitions:
        if name == omit:
            continue
        if name == 'allocation' and wrong_lifecycle:
            section = 2
        indices[name] = len(symbols) // 24
        at = len(strings)
        strings.extend(name.encode() + b'\0')
        symbols.extend(struct.pack('<IBBHQQ', at, 0x10 | kind, 0, section, value, size))
    def rela(entries):
        return b''.join(struct.pack('<QQq', at, (indices[name] << 32) | kind, 0)
                        for at, name, kind in entries if name in indices)
    text_calls = [(8, '__free_pages', 283), (12, 'module_put', 283),
                  (40, 'try_module_get', 283), (44, '__alloc_pages_nodemask', call_kind),
                  (48, 'module_put', 283), (52, 'q3_buddy_fit_release', 283),
                  (76, 'sysfs_emit', 283)]
    if duplicate_call:
        text_calls.append((56, '__alloc_pages_nodemask', 283))
    version_data = b''.join(struct.pack('<Q', v) + k.encode().ljust(56, b'\0')
                            for k, v in imports.items())
    names = ['', '.text', '.init.text', '.exit.text', '.bss', '.data', '.modinfo',
             '__versions', '.strtab', '.symtab', '.rela.init.text', '.rela.text',
             '.rela.exit.text', '.shstrtab']
    payloads = [b'', bytes(text), init, exit_code, b'', b'\0' * 96, info,
                version_data, bytes(strings), bytes(symbols),
                rela([(8, 'q3_buddy_fit_acquire', 283), (12, 'q3_buddy_fit_release', 283)]),
                rela(text_calls), rela([(8, 'sysfs_remove_file_ns', 283), (12, 'kobject_put', 283)]), b'']
    name_table, offsets = bytearray(b'\0'), [0]
    for name in names[1:]:
        offsets.append(len(name_table))
        name_table.extend(name.encode() + b'\0')
    payloads[-1] = bytes(name_table)
    blob, headers = bytearray(64), []
    for i, data in enumerate(payloads):
        at = len(blob)
        blob.extend(data)
        kind = 0 if not i else 8 if i == 4 else 3 if i in (8, 13) else 2 if i == 9 else 4 if i in (10, 11, 12) else 1
        flags = 6 if i in (1, 2, 3) else 3 if i in (4, 5) else 0
        link = 8 if i == 9 else 9 if kind == 4 else 0
        target = {10: 2, 11: 1, 12: 3}.get(i, 0)
        headers.append(struct.pack('<IIQQQQIIQQ', offsets[i], kind, flags, 0, at,
                                   2048 if i == 4 else len(data), link, target, 1,
                                   24 if kind in (2, 4) else 0))
    table_at = len(blob)
    blob.extend(b''.join(headers))
    blob[:7] = b'\x7fELF\x02\x01\x01'
    struct.pack_into('<HHI', blob, 16, 1, 183, 1)
    struct.pack_into('<Q', blob, 40, table_at)
    struct.pack_into('<HHHHHH', blob, 52, 64, 0, 0, 64, len(headers), 13)
    return bytes(blob)


def rejected(function, *args):
    try:
        function(*args)
    except ValueError:
        return
    raise AssertionError('invalid artifact accepted')


good = fixture()
result = m.inspect_module(good, stock)
assert result['fixed_import_policy_passed'] and result['allocator_refcount_call_policy_passed']
assert m.inspect_module(fixture(duplicate_mapping=True), stock)['retained_core_storage']['allocation'] == 144
for key in ('instruction_cfg_fully_verified', 'deployment_enabled', 'hardware_tested',
            'ownership_acquired', 'boot_ready'):
    assert result[key] is False
for bad in (b'', good[:63], good[:-1], fixture(omit='allocation'),
            fixture(omit='q3_buddy_fit_release'), fixture(omit='__alloc_pages_nodemask'),
            fixture(bad_marker='pac'), fixture(bad_marker='bti'), fixture(wrong_size=True),
            fixture(wrong_lifecycle=True), fixture(call_kind=282), fixture(duplicate_call=True),
            fixture(info=metadata + b'license=GPL\0'),
            fixture(info=metadata.replace(b'run_once:bool', b'run_once:int')),
            fixture(imports={k: v + 1 for k, v in versions.items()}),
            fixture(imports={**versions, 'cma_alloc': 12})):
    rejected(m.inspect_module, bad, stock)
for text in (stock.replace('vmlinux', 'provider', 1), stock + stock.splitlines()[0] + '\n',
             stock.replace('EXPORT_SYMBOL_GPL\n', 'EXPORT_SYMBOL_GPL private\n', 1)):
    rejected(m.inspect_module, good, text)
for offset, fmt, value in ((18, '<H', 62), (40, '<Q', len(good)), (58, '<H', 1)):
    bad = bytearray(good)
    struct.pack_into(fmt, bad, offset, value)
    rejected(m.inspect_module, bytes(bad), stock)
config = ''.join('CONFIG_' + name + '=y\n' for name in p.REQUIRED)
p.check_config(config)
for key in p.REQUIRED:
    rejected(p.check_config, config.replace('CONFIG_' + key + '=y\n', ''))
for key in ('MODULE_FORCE_LOAD', 'MODULE_FORCE_UNLOAD', 'CFI_PERMISSIVE', 'LTO_CLANG_THIN'):
    rejected(p.check_config, config + 'CONFIG_' + key + '=y\n')
for cfi in (True, False):
    flags = m.base.BASE_FLAGS | (m.base.CFI_FLAGS if cfi else frozenset()) | {
        '-mbranch-protection=pac-ret+leaf+bti'}
    cmd = 'cmd_test := clang ' + ' '.join(sorted(flags))
    p.check_command(cmd, cfi)
    for flag in ('-fno-lto', '-fno-stack-protector', '-mbranch-protection=none',
                 '-fno-sanitize=cfi'):
        rejected(p.check_command, cmd + ' ' + flag, cfi)
print('PASS buddy ELF: fixed imports/CRCs/provider/namespace, core 144-byte handle record, '
      'call ownership/counts, reader/exit, PAC/SCS/BTI, flags and malformed mutations; no deployment')
