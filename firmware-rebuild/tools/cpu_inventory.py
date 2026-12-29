# SPDX-License-Identifier: Apache-2.0
"""Cross-check the stack auditor's C33 boundary accounting against linked ELF files."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from elftools.elf.elffile import ELFFile

ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / 'profiles/system-c-recovery-9288s.json'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def category(kind):
    # Count a mixed entry once. Do not count its whole section as assembly.
    if kind == 'dictionary_speech_frame':
        return 'speech_frame_abi'
    if kind.startswith('prefix_timing_'):
        return 'timed_power_setup'
    if kind.startswith('iram_Delay'):
        return 'calibrated_delay'
    if kind.startswith('iram_'):
        return 'wake_vectors'
    if kind.startswith(('speech_', 'usb_ie_', 'usb_halt')):
        return 'accumulator_or_processor_control'
    if kind.startswith(('soft_register_', 'integer_divmod_')):
        return 'arithmetic_register_abi'
    if kind.startswith(('service_reti', 'uart_error_reti')):
        return 'service_return'
    if kind.startswith(('dict_', 'text_', 'skin_', 'glyph_')):
        return 'legacy_argument_or_result_abi'
    if kind.startswith(('schedule_', 'irq_', 'queue_', 'cpu_', 'clock_')):
        return 'scheduler_frame_or_irq_state'
    if kind.startswith(('usb_', 'gpio_', 'uart_', 'fault_', 'timer_', 'display_')):
        return 'peripheral_or_exception_frame'
    require(kind in ('launcher_power_handoff', 'cold_reset', 'system_start'), kind)
    return 'startup_or_power_transition'


def collect(profile, audit):
    entries = {v['name']: v for v in profile['functions']}
    rows = {v['name']: v for v in audit['functions']}
    support = {v['name']: v for v in profile['cpu_support']}
    extra = {v['name']: v for v in audit['CPU_support_audited']}
    require(entries.keys() == rows.keys() and len(rows) == len(audit['functions']) ==
            len(profile['functions']), 'entry manifest')
    require(support.keys() == extra.keys() and len(support) == len(profile['cpu_support']) ==
            len(audit['CPU_support_audited']) and not support.keys() & entries.keys(), 'support manifest')
    result = {}
    for name, declared in {**entries, **support}.items():
        helper = name in support
        actual = extra[name] if helper else rows[name]
        bound = declared if helper else declared.get('cpu_boundary')
        if not bound:
            require('CPU_assembly_bytes' not in actual, 'unlisted CPU contribution ' + name)
            continue
        body = bound.get('body') or bound.get('body_provider')
        count = actual.get('CPU_assembly_bytes', 0)
        size = actual['code_section_bytes']
        require(actual['source'] == declared['source'] and actual['kind'] == bound['kind'], name)
        require(bool(body) == bool(actual.get('C_body')), 'body ' + name)
        require(type(count) is int and 0 <= count <= size and count % 2 == 0, 'CPU bytes ' + name)
        result[name] = dict(source=declared['source'], kind=bound['kind'],
                            category=category(bound['kind']), supporting_function=helper,
                            section_bytes=size, assembly_bytes=count, body=body,
                            reference_address=actual['address'], reference_body=actual.get('C_body'))
    require(sum(r['assembly_bytes'] for r in result.values()) ==
            audit['CPU_assembly_boundary_bytes'], 'assembly total')
    require(sum('CPU_assembly_bytes' in r for r in rows.values()) ==
            audit['entries_with_CPU_assembly_boundary'], 'assembly count')
    return result


def verify_elf(path, rows, reference):
    wanted = set(rows) | {r['body'] for r in rows.values() if r['body']}
    with path.open('rb') as stream:
        elf = ELFFile(stream)
        require(elf.elfclass == 32 and elf.little_endian, 'expected a 32-bit little-endian ELF')
        table = elf.get_section_by_name('.symtab')
        symbols = {}
        for sym in table.iter_symbols():
            if sym.name not in wanted or sym['st_shndx'] == 'SHN_UNDEF':
                continue
            if sym['st_info']['type'] != 'STT_FUNC':
                continue
            require(sym.name not in symbols, 'duplicate symbol ' + sym.name)
            symbols[sym.name] = (sym['st_value'], sym['st_shndx'])
        require(wanted == symbols.keys(), 'absent symbols ' + str(sorted(wanted - symbols.keys())))
        sections = {}
        addresses = {}
        for name, row in rows.items():
            start, index = symbols[name]
            section = elf.get_section(index)
            # A public symbol may cover only a prologue. The audited extent is
            # the output section, which also owns the private continuation.
            require(index not in sections and section['sh_flags'] & 6 == 6, name)
            require(start == section['sh_addr'] and section['sh_size'] == row['section_bytes'], name)
            sections[index] = name
            target = None
            if row['body']:
                target, idx = symbols[row['body']]
                code = elf.get_section(idx)
                require(code['sh_flags'] & 6 == 6 and code['sh_addr'] <= target <
                        code['sh_addr'] + code['sh_size'], 'non-executable body ' + name)
            if reference:
                require(start == int(row['reference_address'], 16), 'address ' + name)
                if target is not None:
                    require(target == int(row['reference_body'], 16), 'body address ' + name)
            addresses[name] = dict(address=hex(start), body=hex(target) if target is not None else None,
                                   section=section.name, sha256=sha256(section.data()).hexdigest())
    return dict(elf=digest(path), entries=addresses)


def inventory(profile_file, audit_file, kernel, linked, others):
    profile = json.loads(profile_file.read_bytes())
    audit = json.loads(audit_file.read_bytes())
    require(audit['result'] == 'PASS' and audit['stack_report_objects_identical_to_linked_objects'],
            'needs a completed stack audit')
    require(digest(profile_file) == audit['profile_sha256'] and digest(kernel) ==
            audit['kernel_sha256'], 'audit inputs')
    rows = collect(profile, audit)
    layouts = [verify_elf(p, rows, i == 0) for i, p in enumerate([linked, *others])]
    require(len({r['elf'] for r in layouts}) == len(layouts), 'duplicate layout')
    groups = Counter()
    kinds = Counter()
    for r in rows.values():
        groups[r['category']] += r['assembly_bytes']
        kinds[r['kind']] += r['assembly_bytes']
    ordinary = len(profile['functions']) - sum(not r['supporting_function'] for r in rows.values())
    return dict(result='PASS', profile=digest(profile_file), stack_audit=digest(audit_file),
                kernel=digest(kernel), tooling=digest(Path(__file__)), ordinary=ordinary,
                with_body=sum(bool(r['body']) for r in rows.values()),
                without_separate_body=[name for name, r in rows.items()
                                       if not r['body'] and not r['supporting_function']],
                supplemental_helpers=len(profile['cpu_support']), external_entries=profile['imports'],
                assembly_bytes=sum(groups.values()), by_category=dict(groups), by_kind=dict(kinds),
                rows=rows, layouts=layouts, whole_system_C_complete=False,
                scope='Static section and symbol audit. Byte counts use the audited primary layout. '
                      'No claim of instruction minimality, cycle accuracy or complete firmware recovery.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--build', type=Path, default=ROOT / 'build')
    p.add_argument('--also', type=Path, action='append', default=[])
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    primary = a.build / 'system-linked'
    doc = inventory(PROFILE, a.build / 'c-stack-audit/C-own-stack-audit.json',
                    primary / 'kernel-system-C.bin', primary / 'system-C.elf', a.also)
    with a.out.open('x', encoding='utf-8') as fh:
        json.dump(doc, fh, sort_keys=True, indent=2)
        fh.write('\n')
    print(doc['assembly_bytes'], 'primary CPU bytes,', len(doc['layouts']), 'layouts')
