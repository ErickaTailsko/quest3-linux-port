#!/usr/bin/env python3
"""Read-only checks for the fixed small-CMA artifact; never authorizes deployment."""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import shlex
import struct

spec = importlib.util.spec_from_file_location(
    'cma_identity_primitives', Path(__file__).with_name('verify-cma-identity-module.py'))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)

NAME = 'q3_cma_small'
VERMAGIC = base.VERMAGIC
# Explicit policy: identity APIs + fixed CMA pair, module self-pin, monotonic time
# and the exported architecture datum used by page_to_phys. Not learned from ELF.
IMPORTS = frozenset({
    'module_layout', '__stack_chk_fail', '__ubsan_handle_cfi_check_fail_abort',
    'memstart_addr', 'dma_contiguous_default_area', 'kernel_kobj',
    'param_ops_string', 'param_ops_bool', 'sysfs_remove_file_ns', 'ktime_get',
    'module_put', 'cma_release', 'cma_alloc', 'try_module_get', 'of_find_property',
    'of_find_node_opts_by_path', 'cma_get_name', 'strcmp', 'of_reserved_mem_lookup',
    'of_property_read_u64', 'of_device_is_compatible', 'of_device_is_available',
    'sysfs_emit', 'sysfs_create_file_ns', 'snprintf', 'kobject_put',
    'kobject_create_and_add', 'of_machine_is_compatible', 'strlen',
})
PACIASP, AUTIASP, BTIC = 0xd503233f, 0xd50323bf, 0xd503245f
SCS_PUSH, SCS_POP = 0xf800865e, 0xf85f8e5e
RET = 0xd65f03c0
REQUIRED = (*base.REQUIRED, 'ARM64_PTR_AUTH', 'ARM64_BTI_KERNEL')
CALL_COUNTS = {'cma_alloc': 1, 'cma_release': 1, 'try_module_get': 1, 'module_put': 1}


def check_config(text):
    base.check_config(text)
    for name in REQUIRED:
        if 'CONFIG_' + name + '=y' not in text.splitlines():
            raise ValueError('missing protection: ' + name)
    for name in ('MODULE_FORCE_LOAD', 'MODULE_FORCE_UNLOAD'):
        if 'CONFIG_' + name + '=y' in text.splitlines():
            raise ValueError('forced module operation enabled')


def check_command(text, cfi):
    result = base.check_command(text, cfi)
    tokens = shlex.split(text.splitlines()[0].split(':=', 1)[1])
    branch = '-mbranch-protection=pac-ret+leaf+bti'
    if [t for t in tokens if t.startswith('-mbranch-protection=')] != [branch]:
        raise ValueError('branch protection missing or conflicting')
    if [t for t in tokens if t.startswith('--target=')] != ['--target=aarch64-linux-gnu']:
        raise ValueError('conflicting target')
    if any(t.startswith(('-mabi=ilp32', '-mno-outline-atomics=')) for t in tokens):
        raise ValueError('unreviewed ABI flag')
    return sorted(set(result) | {branch})


def inspect_module(blob, stock_symvers):
    headers, sections = base.elf_sections(blob)
    if any(name.startswith(('__ksymtab', '___ksymtab')) for name in sections):
        raise ValueError('experiment must not export functions')
    for name in ('.modinfo', '__versions', '.symtab'):
        if name not in sections:
            raise ValueError('missing section: ' + name)
    metadata = {}
    for item in sections['.modinfo'][1].split(b'\0'):
        if not item:
            continue
        key, sep, value = item.decode('ascii').partition('=')
        if not sep:
            raise ValueError('malformed modinfo')
        metadata.setdefault(key, []).append(value)
    for key, value in (('name', NAME), ('vermagic', VERMAGIC), ('license', 'GPL'), ('depends', '')):
        if metadata.get(key) != [value]:
            raise ValueError('unexpected metadata: ' + key)
    if sorted(metadata.get('parmtype', [])) != ['attempt:string', 'run_once:bool']:
        raise ValueError('unexpected parameters')
    data = sections['__versions'][1]
    if not data or len(data) % 64:
        raise ValueError('invalid version record size')
    versions = {}
    for offset in range(0, len(data), 64):
        crc = struct.unpack_from('<Q', data, offset)[0]
        name = base.cstring(data[offset + 8:offset + 64], 0)
        if not name or name in versions or crc > 0xffffffff:
            raise ValueError('invalid/duplicate version')
        versions[name] = crc
    if set(versions) != IMPORTS:
        raise ValueError('imports differ from fixed experiment policy')
    exports = {}
    for line in stock_symvers.splitlines():
        fields = line.split()
        if len(fields) not in (4, 5) or fields[1] in exports:
            raise ValueError('malformed/duplicate export')
        exports[fields[1]] = (int(fields[0], 16), fields[2], fields[3], fields[4:])
    for name, crc in versions.items():
        entry = exports.get(name)
        if (entry is None or entry[0:2] != (crc, 'vmlinux') or entry[3] or
                entry[2] not in ('EXPORT_SYMBOL', 'EXPORT_SYMBOL_GPL')):
            raise ValueError('CRC/provider/namespace mismatch: ' + name)

    sym_header, data = sections['.symtab']
    link = sym_header[6]
    if (sym_header[1] != 2 or sym_header[9] != 24 or len(data) % 24 or
            not 0 < link < len(headers) or headers[link][1] != 3):
        raise ValueError('invalid symbol table')
    sh = headers[link]
    if sh[4] + sh[5] > len(blob):
        raise ValueError('invalid symbol strings')
    strings = blob[sh[4]:sh[4] + sh[5]]
    section_names = {h: name for name, (h, _) in sections.items()}
    symbols, defined, undefined = [], {}, set()
    for offset in range(0, len(data), 24):
        name_offset, info, _, index, value, size = struct.unpack_from('<IBBHQQ', data, offset)
        name = base.cstring(strings, name_offset)
        item = dict(name=name, info=info, section=index, value=value, size=size)
        symbols.append(item)
        if not name:
            continue
        if index == 0:
            undefined.add(name)
        elif index < len(headers):
            if value + size > headers[index][5]:
                raise ValueError('symbol outside section: ' + name)
            # AArch64 local code/data mapping markers may legitimately repeat
            # across merged translation units; they are not callable definitions.
            if info & 15 == 0 and re.fullmatch(r'\$[xd](?:\.\d+)?', name):
                continue
            if name in defined:
                raise ValueError('duplicate definition: ' + name)
            defined[name] = item
    if undefined != IMPORTS - {'module_layout'}:
        raise ValueError('undefined symbols differ from versions')

    def symbol(name, kind, expected_section=None):
        s = defined.get(name)
        if s is None or s['info'] & 15 != kind or not s['size']:
            raise ValueError('missing/bad symbol: ' + name)
        h = headers[s['section']]
        if expected_section and section_names[h] != expected_section:
            raise ValueError('wrong lifecycle section: ' + name)
        return s, h

    observations = {}
    for name, section in (('init_module', '.init.text'), ('cleanup_module', '.exit.text'),
                          ('report_show', '.text')):
        s, h = symbol(name, 2, section)
        if h[1] != 1 or h[2] & 6 != 6 or s['size'] % 4:
            raise ValueError('invalid executable body')
        body = blob[h[4] + s['value']:h[4] + s['value'] + s['size']]
        words = struct.unpack('<' + 'I' * (len(body) // 4), body)
        # Marker consistency only, NOT full instruction/CFG or PAC proof.
        if not words or words[0] != PACIASP or not all(
                word in words for word in (AUTIASP, SCS_PUSH, SCS_POP, RET)):
            raise ValueError('PAC/SCS markers absent: ' + name)
        observations[name] = dict(section=section, bytes=s['size'],pac_scs_markers=True)
    for name in ('init_module.cfi_jt', 'report_show.cfi_jt', 'cleanup_module.cfi_jt'):
        s, h = symbol(name, 2, '.text')
        if h[2] & 6 != 6 or s['size'] != 8 or struct.unpack_from(
                '<I', blob, h[4] + s['value'])[0] != BTIC:
            raise ValueError('missing BTI CFI landing pad: ' + name)
    symbol('__cfi_check', 2, '.text')
    for name in ('__cfi_jt_init_module', '__cfi_jt_cleanup_module',
                 '__param_run_once', '__param_attempt'):
        symbol(name, 1)
    core = {}
    for name in ('report', 'report_ready', 'run_once', 'attempt', 'report_kobj'):
        s, h = symbol(name, 1, '.bss')
        if h[2] & 3 != 3:
            raise ValueError('core object not writable/allocated')
        core[name] = s['size']
    if core['report'] != 1024 or core['attempt'] != 33:
        raise ValueError('unexpected fixed buffer size')
    # Clang Full LTO scalarizes this source's record. Verify retained objects,
    # but leave field-to-object and path analysis to linked disassembly review.
    for name in ('record.0', 'record.1'):
        s, _ = symbol(name, 1, '.bss')
        if s['size'] != 8:
            raise ValueError('retained handle storage missing')

    references = []
    for name, (h, data) in sections.items():
        if h[1] != 4:  # SHT_RELA
            continue
        if (h[9] != 24 or len(data) % 24 or h[6] != headers.index(sym_header) or
                not 0 < h[7] < len(headers)):
            raise ValueError('invalid relocation table')
        target_header = headers[h[7]]
        for offset in range(0, len(data), 24):
            location, info, addend = struct.unpack_from('<QQq', data, offset)
            index, kind = info >> 32, info & 0xffffffff
            if index >= len(symbols) or location >= target_header[5]:
                raise ValueError('relocation outside table/section')
            references.append(dict(section=section_names[target_header], offset=location,
                                   symbol=symbols[index]['name'], kind=kind, addend=addend))
    for name, expected_count in CALL_COUNTS.items():
        refs = [x for x in references if x['symbol'] == name]
        if len(refs) != expected_count or any(
                x['section'] != '.init.text' or x['kind'] != 283 or x['addend'] for x in refs):
            raise ValueError('allocator/refcount call count/section differs from policy: ' + name)
    for name, expected in (('report_show', {'sysfs_emit'}),
                           ('cleanup_module', {'sysfs_remove_file_ns', 'kobject_put'})):
        s = defined[name]
        calls = {x['symbol'] for x in references if x['section'] == section_names[headers[s['section']]]
                 and s['value'] <= x['offset'] < s['value'] + s['size'] and x['kind'] in (282, 283)}
        if calls != expected:
            raise ValueError('unexpected reader/exit calls: ' + name)
    return dict(vermagic=VERMAGIC, imported_versioned_symbols={
        name: f'0x{crc:08x}' for name, crc in sorted(versions.items())},
        all_import_crcs_match_supplied_stock=True, undefined_symbols_match_versions=True,
        fixed_import_policy_passed=True, function_marker_observations=observations,
        cfi_jump_table_bti_markers=True, retained_objects_core=True,
        allocator_refcount_direct_call_sites=1, instruction_cfg_fully_verified=False,
        deployment_enabled=False, hardware_tested=False, ownership_acquired=False,
        cache_publication_proven=False, boot_ready=False)


def verify(module, out, source, symvers, stock_config):
    config = (out / '.config').read_bytes()
    supplied, runtime = symvers.read_bytes(), stock_config.read_bytes()
    if (base.digest(config) != base.CONFIG_HASH or base.digest(supplied) != base.SYMVERS_HASH or
            base.digest(runtime) != base.STOCK_CONFIG_HASH or (out / 'Module.symvers').read_bytes() != supplied):
        raise ValueError('input provenance mismatch')
    check_config(config.decode())
    check_config(runtime.decode())
    if (out / 'include/config/kernel.release').read_text().strip() != VERMAGIC.split()[0]:
        raise ValueError('release mismatch')
    if module.with_suffix('.c').read_bytes() != source.read_bytes():
        raise ValueError('source copy mismatch')
    commands = {suffix: check_command((module.parent / ('.' + NAME + suffix)).read_text(), cfi)
                for suffix, cfi in (('.o.cmd', True), ('.mod.o.cmd', False))}
    result = inspect_module(module.read_bytes(), supplied.decode())
    records = re.findall(r'\{\s*(0x[0-9a-fA-F]+),\s*"([^"]+)"\s*\}',
                         module.with_suffix('.mod.c').read_text())
    generated = {name: f'0x{int(crc, 16):08x}' for crc, name in records}
    if len(records) != len(generated) or generated != result['imported_versioned_symbols']:
        raise ValueError('generated versions differ from ELF')
    return dict(result, artifact_checks_passed=True, module_sha256=base.digest(module.read_bytes()),
                module_bytes=module.stat().st_size, source_sha256=base.digest(source.read_bytes()),
                prepared_config_sha256=base.digest(config), stock_config_sha256=base.digest(runtime),
                symvers_sha256=base.digest(supplied), checked_compile_flags=commands,
                metadata_translation_unit_cfi_exempt=True,
                scope='offline consistency and marker checks, not execution or full CFG proof')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('module', 'out', 'source', 'symvers', 'stock-config'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.module, args.out, args.source, args.symvers, args.stock_config), indent=2))
    except (OSError, ValueError, struct.error) as error:
        parser.exit(2, str(error) + '\n')
