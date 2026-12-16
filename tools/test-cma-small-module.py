#!/usr/bin/env python3
"""Synthetic ELF mutation checks for small-CMA policy, not executable kernel tests."""
import importlib.util
from pathlib import Path
import struct
import tempfile

spec = importlib.util.spec_from_file_location('small_verifier', Path(__file__).with_name('verify-cma-small-module.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
versions = {name: i for i, name in enumerate(sorted(m.IMPORTS), 1)}
stock = ''.join(f'0x{crc:08x}\t{name}\tvmlinux\tEXPORT_SYMBOL_GPL\n' for name, crc in versions.items())
metadata = ('name=q3_cma_small\0license=GPL\0depends=\0vermagic=' + m.VERMAGIC +
            '\0parmtype=run_once:bool\0parmtype=attempt:string\0').encode()


def fixture(*, info=metadata, imports=None, omit='', bad_marker='', call_kind=283,
            wrong_lifecycle=False, duplicate_call=False, duplicate_mapping=False):
    imports = versions if imports is None else imports
    words = lambda values: struct.pack('<' + 'I' * len(values), *values)
    text = bytearray(words([m.PACIASP, m.SCS_PUSH, 0x94000000, m.SCS_POP, m.AUTIASP, m.RET,
                            m.PACIASP, m.AUTIASP, m.RET] +
                           [m.BTIC, 0x14000000] * 3))
    init = bytearray(words([m.PACIASP, m.SCS_PUSH] + [0x94000000] * 4 +
                           [m.SCS_POP, m.AUTIASP, m.RET]))
    exit_code = words([m.PACIASP, m.SCS_PUSH, 0x94000000, 0x94000000, m.SCS_POP, m.AUTIASP, m.RET])
    if bad_marker == 'pac':
        struct.pack_into('<I', init, 0, 0)
    if bad_marker == 'bti':
        struct.pack_into('<I', text, 36, 0)
    version_data = b''.join(struct.pack('<Q', crc) + name.encode().ljust(56, b'\0')
                            for name, crc in imports.items())
    names = ['', '.text', '.init.text', '.exit.text', '.bss', '.data', '.modinfo',
             '__versions', '.strtab', '.symtab', '.rela.init.text', '.rela.text',
             '.rela.exit.text', '.shstrtab']
    definitions = [
        ('report_show', 2, 1, 0, 24), ('__cfi_check', 2, 1, 24, 12),
        ('init_module.cfi_jt', 2, 1, 36, 8), ('report_show.cfi_jt', 2, 1, 44, 8),
        ('cleanup_module.cfi_jt', 2, 1, 52, 8),
        ('init_module', 2, 2, 0, len(init)), ('cleanup_module', 2, 3, 0, len(exit_code)),
        ('report', 1, 4, 0, 1024), ('report_ready', 1, 4, 1024, 1),
        ('run_once', 1, 4, 1025, 1), ('attempt', 1, 4, 1026, 33),
        ('report_kobj', 1, 4, 1064, 8), ('record.0', 1, 4, 1072, 8),
        ('record.1', 1, 4, 1080, 8), ('__cfi_jt_init_module', 1, 5, 0, 8),
        ('__cfi_jt_cleanup_module', 1, 5, 8, 8), ('__param_run_once', 1, 5, 16, 40),
        ('__param_attempt', 1, 5, 56, 40),
    ]
    if duplicate_mapping:
        definitions += [('$d.3', 0, 1, 0, 0), ('$d.3', 0, 2, 0, 0)]
    strings = bytearray(b'\0')
    symbols = bytearray(24)
    indices = {}
    for name, kind, section, value, size in [
            (n, 0, 0, 0, 0) for n in sorted(imports) if n != 'module_layout'] + definitions:
        if name == omit:
            continue
        if name == 'record.1' and wrong_lifecycle:
            section = 2
        indices[name] = len(symbols) // 24
        name_offset = len(strings)
        strings.extend(name.encode() + b'\0')
        symbols.extend(struct.pack('<IBBHQQ', name_offset, 0x10 | kind, 0, section, value, size))
    def rela(entries):
        return b''.join(struct.pack('<QQq', offset, (indices[name] << 32) | kind, 0)
                        for offset, name, kind in entries if name in indices)
    calls = [(8, 'try_module_get', 283), (12, 'cma_alloc', call_kind),
             (16, 'cma_release', 283), (20, 'module_put', 283)]
    if duplicate_call:
        calls.append((24, 'cma_alloc', 283))
    payloads = [b'', bytes(text), bytes(init), exit_code, b'', b'\0' * 96, info,
                version_data, bytes(strings), bytes(symbols), rela(calls),
                rela([(8, 'sysfs_emit', 283)]),
                rela([(8, 'sysfs_remove_file_ns', 283), (12, 'kobject_put', 283)]), b'']
    name_table = bytearray(b'\0')
    offsets = [0]
    for name in names[1:]:
        offsets.append(len(name_table))
        name_table.extend(name.encode() + b'\0')
    payloads[-1] = bytes(name_table)
    blob, headers = bytearray(64), []
    for i, data in enumerate(payloads):
        offset = len(blob)
        blob.extend(data)
        kind = 0 if not i else 8 if i == 4 else 3 if i in (8, 13) else 2 if i == 9 else 4 if i in (10, 11, 12) else 1
        flags = 6 if i in (1, 2, 3) else 3 if i in (4, 5) else 0
        link = 8 if i == 9 else 9 if kind == 4 else 0
        target = {10: 2, 11: 1, 12: 3}.get(i, 0)
        headers.append(struct.pack('<IIQQQQIIQQ', offsets[i], kind, flags, 0, offset,
                                   2048 if i == 4 else len(data), link, target, 1,
                                   24 if kind in (2, 4) else 0))
    table = len(blob)
    blob.extend(b''.join(headers))
    blob[:7] = b'\x7fELF\x02\x01\x01'
    struct.pack_into('<HHI', blob, 16, 1, 183, 1)
    struct.pack_into('<Q', blob, 40, table)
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
assert result['fixed_import_policy_passed']
for key in ('instruction_cfg_fully_verified', 'deployment_enabled', 'hardware_tested',
            'ownership_acquired', 'cache_publication_proven', 'boot_ready'):
    assert result[key] is False
assert m.inspect_module(fixture(duplicate_mapping=True), stock)['retained_objects_core']
for blob in (b'', good[:63], good[:-1], fixture(omit='report_show'),
             fixture(omit='record.1'), fixture(omit='cma_alloc'),
             fixture(bad_marker='pac'), fixture(bad_marker='bti'),
             fixture(wrong_lifecycle=True), fixture(call_kind=257), fixture(duplicate_call=True),
             fixture(info=metadata + b'license=GPL\0'),
             fixture(info=metadata.replace(b'run_once:bool', b'run_once:int')),
             fixture(imports={k: v + 1 for k, v in versions.items()}),
             fixture(imports={**versions, 'alloc_contig_range': 123})):
    rejected(m.inspect_module, blob, stock)
for offset, fmt, value in ((18, '<H', 62), (40, '<Q', len(good)), (58, '<H', 1)):
    blob = bytearray(good)
    struct.pack_into(fmt, blob, offset, value)
    rejected(m.inspect_module, bytes(blob), stock)
for text in (stock.replace('vmlinux', 'provider', 1), stock + stock.splitlines()[0] + '\n',
             stock.replace('EXPORT_SYMBOL_GPL\n', 'EXPORT_SYMBOL_GPL private\n', 1)):
    rejected(m.inspect_module, good, text)
config = ''.join('CONFIG_' + name + '=y\n' for name in m.REQUIRED)
m.check_config(config)
for key in m.REQUIRED:
    rejected(m.check_config, config.replace('CONFIG_' + key + '=y\n', ''))
for key in ('MODULE_FORCE_LOAD', 'MODULE_FORCE_UNLOAD', 'CFI_PERMISSIVE', 'LTO_CLANG_THIN'):
    rejected(m.check_config, config + 'CONFIG_' + key + '=y\n')
for cfi in (True, False):
    flags = m.base.BASE_FLAGS | (m.base.CFI_FLAGS if cfi else frozenset()) | {
        '-mbranch-protection=pac-ret+leaf+bti'}
    command = 'cmd_test := clang ' + ' '.join(sorted(flags))
    m.check_command(command, cfi)
    for flag in flags:
        rejected(m.check_command, command.replace(flag, ''), cfi)
    for flag in ('-mbranch-protection=none', '--target=x86_64-linux-gnu', '-fno-lto', '-flto=thin'):
        rejected(m.check_command, command + ' ' + flag, cfi)

# Full provenance path with synthetic inputs; only this private test instance's
# expected hashes are changed. Production constants/files are not edited.
root = Path(__file__).resolve().parents[1] / 'private-diagnostics/host-test-tmp'
root.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(prefix='small-artifact-', dir=root) as temporary:
    p = Path(temporary)
    module = p / (m.NAME + '.ko')
    module.write_bytes(good)
    source = p / 'reviewed.c'
    source.write_text('/* synthetic fixture */\n')
    module.with_suffix('.c').write_bytes(source.read_bytes())
    symvers = p / 'stock.symvers'
    symvers.write_text(stock)
    runtime = p / 'stock.config'
    runtime.write_text(config)
    (p / '.config').write_text(config)
    (p / 'Module.symvers').write_text(stock)
    release = p / 'include/config/kernel.release'
    release.parent.mkdir(parents=True)
    release.write_text(m.VERMAGIC.split()[0] + '\n')
    m.base.CONFIG_HASH = m.base.STOCK_CONFIG_HASH = m.base.digest(config.encode())
    m.base.SYMVERS_HASH = m.base.digest(stock.encode())
    for suffix, cfi in (('.o.cmd', True), ('.mod.o.cmd', False)):
        flags = m.base.BASE_FLAGS | (m.base.CFI_FLAGS if cfi else frozenset()) | {
            '-mbranch-protection=pac-ret+leaf+bti'}
        (p / ('.' + m.NAME + suffix)).write_text('cmd_test := clang ' + ' '.join(sorted(flags)) + '\n')
    generated = ''.join(f'{{ 0x{crc:08x}, "{name}" }},\n' for name, crc in versions.items())
    module.with_suffix('.mod.c').write_text(generated)
    args = (module, p, source, symvers, runtime)
    assert m.verify(*args)['artifact_checks_passed']
    for path, bad in ((p / '.config', config + '\n'), (p / 'Module.symvers', stock + '\n'),
                      (runtime, config + '\n'), (release, 'wrong\n'),
                      (module.with_suffix('.c'), 'wrong\n'),
                      (module.with_suffix('.mod.c'), generated + generated.splitlines()[0] + '\n')):
        before = path.read_bytes()
        path.write_text(bad)
        rejected(m.verify, *args)
        path.write_bytes(before)
print('PASS small-CMA artifact checks: synthetic ELF/imports/CRCs, lifecycle storage, direct-call/marker negatives, config/flags/provenance; no runtime approval')
