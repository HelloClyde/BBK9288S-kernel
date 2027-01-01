# SPDX-License-Identifier: Apache-2.0
"""Bind the three original BDA address tables to their C implementations.

Check signatures at the defining source files, not just at the registry.
Only read table addresses as data. The SDK's own types govern each call.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from source_tree import sources
import re
import struct
import subprocess
from elftools.elf.elffile import ELFFile
from typed_api_adapters import selected_API_adapters

FW = Path(__file__).resolve().parents[1]
TABLES = {'gui': (0x2000324, 470), 'ros': (0x2000a7c, 57), 'fs': (0x20002ac, 30)}
EMPTY = {0x1c0, 0x538, 0x53c, 0x580, 0x614}
CONTRACT = FW/'abi/native_bda_providers.h'
PROFILE = FW/'profiles/subsystems-9288s.json'


def need(ok, why):
    if not ok:
        raise ValueError('BDA exports: ' + why)


def inventory(spec):
    digest = sha256(PROFILE.read_bytes()).hexdigest()
    need(digest == '29cd9d7c8521736e1a592d98aafc9c5d66ae7664c50af4a401c67fa9cb9d1ecc',
         'unexpected BDA slot profile')
    return resolve(spec, json.loads(PROFILE.read_bytes()))


def resolve(spec, sdk):
    need(spec['source_sha256'] == sdk['source_sha256'], 'source identity')
    selected = selected_API_adapters(spec, sdk)
    functions = {int(r['start'], 0): r['name'] for r in spec['functions']}
    need(len(functions) == len(spec['functions']), 'duplicate function address')
    slots, aliases, names = {}, {}, set()
    for t in sdk['api_tables']:
        key = t['id']
        start, count = TABLES[key]
        need(key not in slots and t['count'] == len(t['entries']) == count and
             int(t['address'], 0) == start, 'table extent ' + key)
        values = []
        for i, entry in enumerate(t['entries']):
            address, symbol = int(entry['address'], 0), entry['symbol']
            off = 4*i
            need(int(entry['offset'], 0) == off, 'slot order')
            need((address == 0) == (key == 'gui' and off in EMPTY), 'reserved slot')
            if address == 0:
                values.append(None)
                continue
            owner = functions.get(address)
            need(owner, 'no C entry for ' + symbol)
            if start+off in selected:
                adapter = selected[start+off]
                need(adapter['owning_provider'] == owner and
                     adapter['original_symbol'] == symbol, 'adapter owner')
                owner = adapter['provider']
            need(re.fullmatch(r'native_\w+', owner) and owner not in names, 'duplicate provider')
            names.add(owner)
            values.append(owner)
            if owner != symbol:
                need(key == 'gui' and symbol not in aliases, 'unexpected alias ' + symbol)
                aliases[symbol] = owner
        slots[key] = values
    need(slots.keys() == TABLES.keys() and len(names) == 552 and
         len(aliases) == 383 and not names.intersection(aliases), 'provider set')
    header = CONTRACT.read_text('utf8')
    declared = re.findall(r'^extern [^;\n]*?\b(native_\w+)\(', header, re.MULTILINE)
    need(len(declared) == len(names) and set(declared) == names, 'C prototype set')
    return slots, aliases


def table_source(slots):
    lines = ['/* BDA address storage. Do not call through the erased type. */',
             '#include "native_bda_providers.h"',
             'typedef void (*native_api_address)(void);',
             '_Static_assert(sizeof(native_api_address)==4, "BDA pointer width");']
    for key in TABLES:
        values = slots[key]
        lines.extend([f'__attribute__((used,aligned(4),section(".native_api_{key}")))',
                      f'const native_api_address native_api_{key}[{len(values)}] = {{'])
        for i, owner in enumerate(values):
            value = '(native_api_address)' + owner if owner else '0'
            lines.append(f'    [{i}] = {value},')
        lines.append('};')
    return '\n'.join(lines) + '\n'


def remove_aliases(script, aliases):
    # Compare complete assignments. Never rewrite a symbol inside another name.
    expected = {name + ' = ' + owner + ';' for name, owner in aliases.items()}
    seen = set()
    result = []
    for line in script.splitlines(keepends=True):
        text = line.strip()
        if text in expected:
            need(text not in seen, 'duplicate linker alias')
            seen.add(text)
        else:
            result.append(line)
    need(seen == expected, 'missing or redirected linker alias')
    after = ''.join(result)
    need(not aliases.keys() & set(re.findall(r'\b\w+\b', after)), 'remaining alias use')
    return after


def compile_check(spec, compiler, jobs, *, includes=None):
    tree = sources()
    units = sorted({f['source'] for f in spec['functions']} | {'native_runtime_table.c'})
    def check(name):
        file = tree.file(name)
        call = [compiler,'--target=s1c33-none-elf','-ffreestanding','-fno-builtin',
                '-Werror','-fsyntax-only','-include',CONTRACT,*(includes or tree.includes),file]
        subprocess.run(call, check=True)
    with ThreadPoolExecutor(max_workers=jobs) as workers:
        list(workers.map(check, units))
    return len(units)


def verify(elf, body, slots, aliases):
    with elf.open('rb') as stream:
        image = ELFFile(stream)
        symbols = image.get_section_by_name('.symtab')
        by_name = {}
        for s in symbols.iter_symbols():
            need(s.name not in aliases, 'retired linker symbol ' + s.name)
            if s['st_info']['bind'] == 'STB_GLOBAL':
                need(s.name not in by_name, 'duplicate global ' + s.name)
                by_name[s.name] = s
        types = Counter()
        for key, (start, size) in TABLES.items():
            label = '.native_api_' + key
            section = image.get_section_by_name(label)
            rela = image.get_section_by_name('.rela' + label)
            need(section and rela and section['sh_flags'] == 2 and
                 section['sh_addr'] == start and section['sh_size'] == size*4 and
                 section['sh_addralign'] == 4 and section['sh_type'] == 'SHT_PROGBITS',
                 'section ' + key)
            need(rela['sh_info'] == image.get_section_index(label) and
                 rela['sh_link'] == image.get_section_index('.symtab') and
                 rela['sh_type'] == 'SHT_RELA', 'relocation target ' + key)
            offset = start - 0x2000000
            data = section.data()
            need(data == body[offset:offset+4*size], 'image table ' + key)
            fields = {}
            for r in rela.iter_relocations():
                loc = r['r_offset'] - start
                need(0 <= loc < size*4 and loc%4 == 0 and loc not in fields and
                     r['r_info_type'] == 2 and r['r_addend'] == 0, 'slot relocation ' + key)
                fields[loc] = symbols.get_symbol(r['r_info_sym']).name
            for i, name in enumerate(slots[key]):
                value, = struct.unpack_from('<I', data, 4*i)
                if name is None:
                    need(not value and 4*i not in fields, 'nonempty reserved entry')
                    continue
                need(fields.pop(4*i, None) == name and name in by_name, 'wrong owner ' + name)
                sym = by_name[name]
                need(sym['st_info']['type'] == 'STT_FUNC' and sym['st_value'] == value and
                     isinstance(sym['st_shndx'], int) and value % 2 == 0, 'ABI target ' + name)
                output = image.get_section(sym['st_shndx'])
                expected = '.c_support' if name == 'native_time_settings_API' else '.c_' + name
                need(output.name == expected and output['sh_flags'] & 6 == 6 and
                     output['sh_addr'] <= value < output['sh_addr'] + output['sh_size'],
                     'wrong code section ' + name)
                types[key] += 1
            need(not fields, 'extra relocation ' + key)
        need(types == {'gui':465, 'ros':57, 'fs':30}, 'linked providers')
    return dict(entries=dict(types), reserved=len(EMPTY), aliases_removed=len(aliases))
