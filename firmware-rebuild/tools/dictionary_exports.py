# SPDX-License-Identifier: Apache-2.0
"""The SDK locates the table, but gives no reliable dictionary prototypes.
Check the recovered signatures at their actual definitions and both linked
copies against the same source catalog used for the factory replay.
"""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import struct
import subprocess
from elftools.elf.elffile import ELFFile
import typed_dictionary_api as original

SRC = Path(__file__).resolve().parents[1]/'src'
HEADER = SRC/'native_bda_dictionary.h'
DIRECTORY = 0x2000214
TABLES = ((original.PRIMARY, 'native_prefix_dictionary_words', '.native_prefix_tail'),
          (original.MIRROR, 'native_dictionary_mirror', '.native_rodata_tail_before_fs_geometry'))


def need(value, message):
    if not value:
        raise ValueError('dictionary export: ' + message)


def inventory(spec):
    data = original.catalog()
    need(spec['source_sha256'] == data['source_sha256'], 'source identity')
    need(original.selectors(data) == spec['ROM_dictionary_API_slots'], 'slot selection')
    owners = {f['name']: f for f in spec['functions']}
    need(len(owners) == len(spec['functions']), 'duplicated definition')
    for entry in data['entries']:
        name = entry['provider']
        provider = owners.get(name)
        need(provider and provider['start'] == entry['original_target'] and
             provider['source'] == entry['source'] and provider['end'] == entry['provider_end']
             and not provider.get('noreturn'), 'wrong owner ' + name)
        for key in ('cpu_boundary', 'implicit_register_input_contract'):
            need(provider.get(key) == entry.get(key), 'CPU entry ' + name)
    return data['entries']


def compile_check(spec, compiler, jobs):
    rows = inventory(spec)
    declarations = ['#include "native_bda_dictionary.h"']
    for row in rows:
        sig = row['C_signature']
        need(not sig['variadic'] and not sig['unspecified_parameters'], 'unknown signature')
        params = ', '.join(sig['parameters']) or 'void'
        name = row['provider']
        member = name.removeprefix('native_').removeprefix('dictionary_')
        prototype = sig['return'] + ' (*)(' + params + ')'
        declarations.extend([
            f'_Static_assert(__builtin_types_compatible_p(__typeof__(&{name}), {prototype}), "{name}");',
            f'_Static_assert(__builtin_types_compatible_p(__typeof__(((struct dictionary_api *)0)->{member}), {prototype}), "{member}");',
            f'_Static_assert(offsetof(struct dictionary_api, {member}) == {4 * row["index"]}, "{member}");'])
    flags = [compiler, '--target=s1c33-none-elf', '-ffreestanding', '-fno-builtin',
             '-Werror', '-I', SRC, '-fsyntax-only']
    subprocess.run([*flags, '-x', 'c', '-'], input='\n'.join(declarations)+'\n',
                   text=True, check=True)
    def check(source):
        file = SRC/source
        need(file.resolve(strict=True).parent == SRC, 'source path')
        subprocess.run([*flags, '-include', HEADER, file], check=True)
    units = sorted({r['source'] for r in rows})
    with ThreadPoolExecutor(max_workers=jobs) as workers:
        list(workers.map(check, units))
    return dict(providers=len(rows), source_files=len(units), catalog=original.DIGEST,
                signatures='recovered', sdk_prototypes=False)


def function(image, symtab, name, section):
    found = symtab.get_symbol_by_name(name)
    need(found and len(found)==1, 'missing or duplicate definition ' + name)
    sym = found[0]
    need(sym['st_info']['bind']=='STB_GLOBAL' and sym['st_info']['type']=='STT_FUNC'
         and isinstance(sym['st_shndx'], int) and sym['st_shndx'] > 0 and
         sym['st_size'] > 0 and not sym['st_value']%2, 'function ' + name)
    sec = image.get_section(sym['st_shndx'])
    need(sec.name==section and sec['sh_flags']==6 and sec['sh_addr']==sym['st_value'] and
         sec['sh_size'] >= sym['st_size'], 'procedure placement ' + name)
    return sym


def functions(image, rows):
    symtab = image.get_section_by_name('.symtab')
    destinations = {}
    for entry in rows:
        name = entry['provider']
        sym = function(image, symtab, name, '.c_'+name)
        if entry.get('cpu_boundary'):
            # OpenDictSelection saves incoming R1 in R9 then falls into its C body.
            boundary = entry['cpu_boundary']
            body = function(image, symtab, boundary['body'], boundary['body_section'])
            need(sym['st_size']==2 and image.get_section(sym['st_shndx']).data()==bytes.fromhex('192e')
                 and (image['e_type']=='ET_REL' or body['st_value']==sym['st_value']+2),
                 'selection entry and C body')
        destinations[name] = sym['st_value']
    return destinations


def check_objects(out, spec):
    groups = defaultdict(list)
    for row in inventory(spec):
        groups[row['source']].append(row)
    for unit, subset in groups.items():
        file = out/'C'/Path(unit).with_suffix('.o')
        with file.open('rb') as stream:
            image = ELFFile(stream)
            need(image['e_type']=='ET_REL', 'provider object ' + unit)
            functions(image, subset)
    return len(groups)


def verify(elf, body, spec):
    rows = inventory(spec)
    with elf.open('rb') as stream:
        image = ELFFile(stream)
        need(image['e_type']=='ET_EXEC', 'linked image')
        symbols = image.get_section_by_name('.symtab')
        targets = functions(image, rows)
        rels_by_section = defaultdict(list)
        for rel in image.iter_sections():
            if rel['sh_type'] not in ('SHT_RELA', 'SHT_REL'):
                continue
            rels_by_section[rel['sh_info']].append(rel)
        def obj(name, label, addr, size):
            found = symbols.get_symbol_by_name(name)
            need(found and len(found)==1, 'data symbol ' + name)
            obj = found[0]
            sec = image.get_section_by_name(label)
            need(sec and obj['st_info']['type']=='STT_OBJECT' and obj['st_info']['bind']=='STB_GLOBAL'
                 and obj['st_shndx']==image.get_section_index(label) and obj['st_value']==addr and
                 obj['st_size']==size and sec['sh_flags']==2 and sec['sh_addralign']==4 and
                 sec['sh_type']=='SHT_PROGBITS', 'object placement ' + name)
            return sec

        def check(sec, start, expected, records):
            off = start-sec['sh_addr']
            pos = start-0x2000000
            need(off>=0 and off+len(expected)==sec['sh_size'] and
                 sec.data()[off:]==body[pos:pos+len(expected)]==expected, 'contents ' + sec.name)
            rels = rels_by_section[image.get_section_index(sec.name)]
            need(len(rels)==1 and rels[0]['sh_type']=='SHT_RELA' and
                 rels[0]['sh_link']==image.get_section_index('.symtab'), 'relocations ' + sec.name)
            actual = {}
            for r in rels[0].iter_relocations():
                at = r['r_offset']-start
                if at<0:
                    need(start==DIRECTORY and -off<=at<=-4, 'outside directory')
                    continue
                need(at not in actual and r['r_addend']==0 and r['r_info_type']==2, 'pointer relocation')
                actual[at] = symbols.get_symbol(r['r_info_sym']).name
            need(actual==records, 'relocation targets ' + sec.name)

        directory = obj('native_prefix_dictionary_root', '.native_prefix', DIRECTORY, 8)
        check(directory, DIRECTORY, struct.pack('<II', original.PRIMARY, 0), {0:TABLES[0][1]})
        records = {4*row['index']:row['provider'] for row in rows}
        table = b''.join(struct.pack('<I', targets[row['provider']]) for row in rows)
        for addr, label, section in TABLES:
            sec = obj(label, section, addr, len(table))
            need(sec['sh_addr']==addr, 'table start')
            if addr==original.PRIMARY:
                obj('native_prefix_dictionary_reserved', section, addr+len(table), 44)
            check(sec, addr, table+(bytes(44) if addr==original.PRIMARY else b''), records)
        pos = original.MIRROR - 0x2000000 + len(table)
        need(body[pos:pos+44]==bytes(44), 'mirror padding')
        return dict(entries=len(rows), pointers=len(records)*2, directory=hex(DIRECTORY),
                    selection_saved_R1=True, mirror_consumer_verified=False)
