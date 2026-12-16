#!/usr/bin/env python3
"""Offline ELF/CRC/protection checks for q3_buddy_trial; never runs a device."""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import struct

spec = importlib.util.spec_from_file_location(
    'buddy_protection_primitives', Path(__file__).with_name('verify-cma-small-module.py'))
protection = importlib.util.module_from_spec(spec)
spec.loader.exec_module(protection)
base = protection.base
NAME = 'q3_buddy_trial'
VERMAGIC = protection.VERMAGIC
IMPORTS = frozenset({
    'module_layout', '__stack_chk_fail', '__ubsan_handle_cfi_check_fail_abort',
    'kernel_kobj', 'param_ops_string', 'param_ops_bool', 'sysfs_remove_file_ns',
    'ktime_get', 'sysfs_emit', 'sysfs_create_file_ns', 'snprintf', 'kobject_put',
    'kobject_create_and_add', 'of_machine_is_compatible', 'strlen', 'memstart_addr',
    '__alloc_pages_nodemask', 'try_module_get', 'module_put', '__free_pages',
})
CALL_POLICY = {
    'q3_buddy_fit_acquire': ('init_module',),
    'q3_buddy_fit_release': ('init_module', 'q3_buddy_fit_acquire'),
    '__alloc_pages_nodemask': ('q3_buddy_fit_acquire',),
    '__free_pages': ('q3_buddy_fit_release',),
    'try_module_get': ('q3_buddy_fit_acquire',),
    'module_put': ('q3_buddy_fit_acquire', 'q3_buddy_fit_release'),
}


def inspect_module(blob, stock, *, joint=False, metadata_only=False, pattern=False, stage=False, retain=False):
    if retain and not stage:
        raise ValueError('retention requires staging policy')
    if stage and (not joint or metadata_only or pattern):
        raise ValueError('staging requires an independent joint policy')
    if pattern and (metadata_only or not joint):
        raise ValueError('pattern requires a separate joint policy')
    if metadata_only and not joint:
        raise ValueError('metadata trial requires joint policy')
    name_expected = 'q3_joint_trial' if joint else NAME
    imports = IMPORTS | protection.IMPORTS | {'memset'} if joint else IMPORTS
    policy = {
        'joint_acquire': ('init_module',),
        'try_module_get': ('joint_acquire',),
        'cma_alloc': ('joint_acquire',),
        '__alloc_pages_nodemask': ('joint_acquire', 'joint_acquire'),
        '__free_pages': ('unwind',),
        'cma_release': ('unwind',),
        'module_put': ('unwind',),
    } if joint else CALL_POLICY
    if metadata_only or pattern or stage:
        name_expected = 'q3_map_trial'
        imports = imports | {'vabits_actual', 'pfn_valid', 'page_mapped', 'memcpy'}
        policy.update(stream_begin=('init_module',), stream_review=('init_module',),
                      page_mapped=('stream_review',), pfn_valid=('stream_review', 'stream_review'),
                      memcpy=('stream_begin',), memset=('joint_acquire', 'stream_begin', 'init_module'))
    if pattern:
        name_expected = 'q3_pattern_trial'
        policy.update(pattern_trial=('init_module',), stream_begin=('pattern_trial',),
                      stream_review=('pattern_trial', 'one_pass'),
                      page_mapped=('stream_review', 'one_pass'),
                      pfn_valid=('stream_review', 'stream_review', 'one_pass'),
                      memset=policy['memset'] + ('one_pass',))
    if stage:
        name_expected = 'q3_stage_trial'
        imports = imports | {'sha256_update', 'sha256_final'}
        policy.update(stage_trial=('init_module',), stream_begin=('stage_trial',),
                      stream_review=('stage_trial', 'one_pass'), stream_step=('one_pass',) * 2,
                      page_mapped=('stream_review', 'one_pass'),
                      pfn_valid=('stream_review', 'stream_review', 'one_pass'),
                      sha256_update=('stream_step',) * 2, sha256_final=('stream_step',) * 3,
                      memcpy=('stream_begin',) + ('one_pass',) * 3,
                      memset=policy['memset'] + ('stream_step', 'stage_trial', 'stage_trial', 'one_pass'))
    if retain:
        name_expected = 'q3_retain_trial'
        imports = imports | {'msleep', 'read_sanitised_ftr_reg'}
        policy.update(msleep=('stage_trial',), read_sanitised_ftr_reg=('stage_trial',) * 2,
                      ktime_get=('init_module',) * 2 + ('stage_trial',) * 2,
                      stream_review=policy['stream_review'] + ('stage_trial',),
                      memcpy=policy['memcpy'] + ('stage_trial',),
                      memset=policy['memset'] + ('stage_trial',))
    headers, sections = base.elf_sections(blob)
    for required in ('.modinfo', '__versions', '.symtab'):
        if required not in sections:
            raise ValueError('missing section: ' + required)
    if any(n.startswith(('__ksymtab', '___ksymtab')) for n in sections):
        raise ValueError('no exported callable API permitted')
    metadata = {}
    for item in sections['.modinfo'][1].split(b'\0'):
        if item:
            key, sep, value = item.decode('ascii').partition('=')
            if not sep:
                raise ValueError('malformed modinfo')
            metadata.setdefault(key, []).append(value)
    for key, value in (('name', name_expected), ('vermagic', VERMAGIC), ('license', 'GPL'), ('depends', '')):
        if metadata.get(key) != [value]:
            raise ValueError('metadata mismatch: ' + key)
    if sorted(metadata.get('parmtype', [])) != ['attempt:string', 'run_once:bool']:
        raise ValueError('unexpected parameters')
    version_data = sections['__versions'][1]
    if not version_data or len(version_data) % 64:
        raise ValueError('invalid versions')
    versions = {}
    for at in range(0, len(version_data), 64):
        crc = struct.unpack_from('<Q', version_data, at)[0]
        name = base.cstring(version_data[at + 8:at + 64], 0)
        if not name or name in versions or crc > 0xffffffff:
            raise ValueError('invalid/duplicate version')
        versions[name] = crc
    if set(versions) != imports:
        raise ValueError('imports differ from fixed buddy policy')
    exports = {}
    for line in stock.splitlines():
        fields = line.split()
        if len(fields) not in (4, 5) or fields[1] in exports:
            raise ValueError('malformed/duplicate stock export')
        exports[fields[1]] = (int(fields[0], 16), fields[2], fields[3], fields[4:])
    for name, crc in versions.items():
        entry = exports.get(name)
        if (entry is None or entry[:2] != (crc, 'vmlinux') or entry[3] or
                entry[2] not in ('EXPORT_SYMBOL', 'EXPORT_SYMBOL_GPL')):
            raise ValueError('CRC/provider/namespace mismatch: ' + name)

    sym_header, table = sections['.symtab']
    if (sym_header[1] != 2 or sym_header[9] != 24 or len(table) % 24 or
            not 0 < sym_header[6] < len(headers)):
        raise ValueError('invalid symbol table')
    strings_header = headers[sym_header[6]]
    if strings_header[1] != 3 or strings_header[4] + strings_header[5] > len(blob):
        raise ValueError('invalid symbol strings')
    strings = blob[strings_header[4]:strings_header[4] + strings_header[5]]
    symbols, defined, undefined = [], {}, set()
    section_names = {h: name for name, (h, _) in sections.items()}
    for at in range(0, len(table), 24):
        offset, info, _, index, value, size = struct.unpack_from('<IBBHQQ', table, at)
        name = base.cstring(strings, offset)
        item = dict(name=name, kind=info & 15, section=index, value=value, size=size)
        symbols.append(item)
        if not name:
            continue
        if index == 0:
            undefined.add(name)
        elif index < len(headers):
            if value + size > headers[index][5]:
                raise ValueError('symbol outside section')
            if item['kind'] == 0 and re.fullmatch(r'\$[xd](?:\.\d+)?', name):
                continue
            if name in defined:
                raise ValueError('duplicate definition')
            defined[name] = item
    if undefined != imports - {'module_layout'}:
        raise ValueError('undefined/versioned import mismatch')

    def symbol(name, kind, section=None, size=None):
        s = defined.get(name)
        if s is None or s['kind'] != kind or not s['size']:
            raise ValueError('missing/bad symbol: ' + name)
        h = headers[s['section']]
        if (section is not None and section_names[h] != section) or (
                size is not None and s['size'] != size):
            raise ValueError('symbol lifecycle/size mismatch: ' + name)
        return s, h

    functions = {}
    extra = (('stream_begin', '.text'), ('stream_review', '.text')) if metadata_only or pattern or stage else ()
    if stage:
        extra += (('stream_step', '.text'), ('stage_trial', '.init.text'), ('one_pass', '.init.text'))
        symbol('scratch', 1, '.init.data', 4096)
        if retain:
            symbol('second', 1, '.init.data', 680)
        for name, offset, size, digest in (
                ('q3_image', 0, 22643200, 'eb451e39efe78901cbb6074e3f7e9c676ce167d0642189bd423daf75ff6d786f'),
                ('q3_initrd', 22643200, 595037, '32dce3695e184dbea3738c0750d76ae211fe19b564cc23e83375cad04d19e34e'),
                ('q3_template', 23238240, 698776, 'b6aaa9f1bb7827ace33f513130162590aaa9a79b70c10557999f173d4c48ba69')):
            s, h = symbol(name, 1, '.init.rodata.q3inputs', size)
            if h[1] != 1 or h[2] != 2 or h[5] != 23937016 or s['value'] != offset:
                raise ValueError('bad init-only input section')
            if base.digest(blob[h[4]+offset:h[4]+offset+size]) != digest:
                raise ValueError('embedded input mismatch: ' + name)
    if pattern:
        extra += (('pattern_trial', '.text'), ('one_pass', '.text'))
    if (metadata_only or pattern) and 'stream_step' in defined:
        raise ValueError('unexpected payload transform')
    for name, section in (('init_module', '.init.text'), ('cleanup_module', '.exit.text'),
                          ('report_show', '.text'), ('joint_acquire' if joint else 'q3_buddy_fit_acquire', '.text'),
                          ('unwind' if joint else 'q3_buddy_fit_release', '.text'), *extra):
        s, h = symbol(name, 2, section)
        if h[1] != 1 or h[2] & 6 != 6 or s['size'] % 4:
            raise ValueError('invalid function section')
        words = struct.unpack('<' + 'I' * (s['size'] // 4),
                              blob[h[4] + s['value']:h[4] + s['value'] + s['size']])
        if words[0] != protection.PACIASP or not all(w in words for w in
                (protection.AUTIASP, protection.SCS_PUSH, protection.SCS_POP, protection.RET)):
            raise ValueError('PAC/SCS markers missing: ' + name)
        functions[name] = dict(section=section, offset=s['value'], bytes=s['size'])
    for name in ('init_module', 'report_show', 'cleanup_module'):
        s, h = symbol(name + '.cfi_jt', 2, '.text', 8)
        if h[2] & 6 != 6 or struct.unpack_from('<I', blob, h[4] + s['value'])[0] != protection.BTIC:
            raise ValueError('missing BTI CFI landing pad')
    symbol('__cfi_check', 2, '.text')
    core = {}
    extra = (('observed', 680),) if metadata_only or pattern or stage else ()
    if stage:
        extra += (('counts', 40 if retain else 20),)
    if pattern:
        extra += (('counts', 16),)
    for name, size in (('allocation', 184 if joint else 144), ('report', 1024), ('attempt', 33),
                       ('report_ready', 1), ('run_once', 1), ('report_kobj', 8), *extra):
        s, h = symbol(name, 1, '.bss', size)
        if h[2] & 3 != 3:
            raise ValueError('core storage not writable/allocated')
        core[name] = size
    for name in ('__param_run_once', '__param_attempt', '__cfi_jt_init_module',
                 '__cfi_jt_cleanup_module'):
        symbol(name, 1)
    calls, runtime_references = [], []
    for _, (h, data) in sections.items():
        if h[1] != 4:
            continue
        if (h[9] != 24 or len(data) % 24 or h[6] != headers.index(sym_header) or
                not 0 < h[7] < len(headers)):
            raise ValueError('invalid relocation table')
        target = headers[h[7]]
        if stage and section_names[target] == '.init.rodata.q3inputs':
            raise ValueError('relocation into embedded inputs')
        for at in range(0, len(data), 24):
            location, info, addend = struct.unpack_from('<QQq', data, at)
            index, kind = info >> 32, info & 0xffffffff
            if index >= len(symbols) or location >= target[5]:
                raise ValueError('relocation bounds invalid')
            item = dict(section=section_names[target], offset=location,
                        name=symbols[index]['name'], kind=kind, addend=addend)
            if target[2] & 2:
                runtime_references.append(item)
                if kind in (282, 283):
                    calls.append(item)

    def inside(call, function):
        f = functions[function]
        return (call['section'] == f['section'] and
                f['offset'] <= call['offset'] < f['offset'] + f['bytes'])

    for name, owners in policy.items():
        refs = [c for c in runtime_references if c['name'] == name]
        if len(refs) != len(owners) or any(c['kind'] != 283 or c['addend'] for c in refs):
            raise ValueError('allocator/refcount call count/kind differs: ' + name)
        if sorted(next((f for f in owners if inside(c, f)), '') for c in refs) != sorted(owners):
            raise ValueError('allocator/refcount in unreviewed function: ' + name)
    for name, allowed in (('report_show', {'sysfs_emit'}),
                          ('cleanup_module', {'sysfs_remove_file_ns', 'kobject_put'})):
        if {c['name'] for c in calls if inside(c, name)} != allowed:
            raise ValueError('reader/exit has unexpected calls')
    return dict(vermagic=VERMAGIC,
                imported_versioned_symbols={n: f'0x{crc:08x}' for n, crc in sorted(versions.items())},
                all_import_crcs_match_supplied_stock=True, fixed_import_policy_passed=True,
                undefined_symbols_match_versions=True, function_marker_observations=functions,
                cfi_jump_table_bti_markers=True, retained_core_storage=core,
                allocator_refcount_call_policy_passed=True,
                instruction_cfg_fully_verified=False, deployment_enabled=False,
                hardware_tested=False, ownership_acquired=False, boot_ready=False)


def verify(module, out, core, trial, symvers, stock_config, *, joint=False, metadata_only=False, pattern=False, stage=False, retain=False):
    stem = 'joint' if joint else 'buddy_fit'
    module_name = 'q3_joint_trial' if joint else NAME
    config, runtime, stock = (out / '.config').read_bytes(), stock_config.read_bytes(), symvers.read_bytes()
    if (base.digest(config) != base.CONFIG_HASH or base.digest(runtime) != base.STOCK_CONFIG_HASH or
            base.digest(stock) != base.SYMVERS_HASH or (out / 'Module.symvers').read_bytes() != stock):
        raise ValueError('input provenance mismatch')
    protection.check_config(config.decode())
    protection.check_config(runtime.decode())
    if (out / 'include/config/kernel.release').read_text().strip() != VERMAGIC.split()[0]:
        raise ValueError('release mismatch')
    inputs = {}
    inputs_to_check = [core / (stem + '.c'), core / (stem + '.h'), trial / 'trial.c', trial / 'Makefile']
    if joint:
        inputs_to_check.append(core / '../layout-review/returned-layout-core.h')
    units = [stem, 'trial']
    if metadata_only or pattern or stage:
        module_name = 'q3_pattern_trial' if pattern else 'q3_map_trial'
        units.extend(['stream', 'review'])
        inputs_to_check = [trial / name for name in (
            'Makefile', 'trial.c', 'joint.c', 'stream.c', 'review.c',
            '../trim5-joint-fit/joint.c', '../trim5-joint-fit/joint.h',
            '../layout-review/returned-layout-core.h', '../trim5-stream/stream.c',
            '../trim5-stream/stream.h', '../trim5-stream/review.c')]
        if pattern:
            units.append('pattern')
            inputs_to_check.extend([trial / 'pattern.c', trial / 'pattern.h'])
        if stage:
            module_name = 'q3_retain_trial' if retain else 'q3_stage_trial'
            units.append('stage')
            inputs_to_check.extend([trial / 'stage.c', trial / 'stage.h', trial / 'inputs.S'])
    for p in inputs_to_check:
        relative = p.relative_to(trial if metadata_only or pattern or stage else core) if p.parent != trial else p.name
        if p.read_bytes() != (module.parent / relative).read_bytes():
            raise ValueError('source copy mismatch: ' + p.name)
        inputs[str(relative) if metadata_only or pattern or stage else p.name] = base.digest(p.read_bytes())
    commands = {name: protection.check_command((module.parent / ('.' + name + '.o.cmd')).read_text(), True)
                for name in units}
    commands['metadata'] = protection.check_command(
        (module.parent / ('.' + module_name + '.mod.o.cmd')).read_text(), False)
    result = inspect_module(module.read_bytes(), stock.decode(), joint=joint,
                            metadata_only=metadata_only, pattern=pattern, stage=stage, retain=retain)
    records = re.findall(r'\{\s*(0x[0-9a-fA-F]+),\s*"([^"]+)"\s*\}',
                         module.with_suffix('.mod.c').read_text())
    generated = {name: f'0x{int(crc, 16):08x}' for crc, name in records}
    if len(records) != len(generated) or generated != result['imported_versioned_symbols']:
        raise ValueError('generated versions differ from ELF')
    return dict(result, artifact_checks_passed=True,
                module_sha256=base.digest(module.read_bytes()), module_bytes=module.stat().st_size,
                source_sha256=inputs, checked_compile_flags=commands,
                metadata_translation_unit_cfi_exempt=True,
                scope='offline provenance/import/marker/callsite checks, not full CFG or target success')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('module', 'out', 'core', 'trial', 'symvers', 'stock-config'):
        p.add_argument('--' + name, type=Path, required=True)
    args = p.parse_args()
    try:
        print(json.dumps(verify(args.module, args.out, args.core, args.trial,
                                args.symvers, args.stock_config), indent=2))
    except (OSError, ValueError, struct.error) as error:
        p.exit(2, str(error) + '\n')
