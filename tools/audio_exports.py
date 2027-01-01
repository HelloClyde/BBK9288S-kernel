# SPDX-License-Identifier: Apache-2.0
"""Check SDK audio providers and their two-level BDA references in development builds.

No original firmware or private SDK is needed here. The independently checked SDK
slot catalog fixes the ABI, but not the application code size or its final address.
"""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from source_tree import sources
import re
import struct
import subprocess
from elftools.elf.elffile import ELFFile
from typed_audio_api import ROWS, SIGNATURES, SOURCE, RT_SHA

FW = Path(__file__).resolve().parents[1]
ROOT, TABLE = 0x200020c, 0x2000234
ROOT_NAME = 'native_prefix_audio_root'
TABLE_NAME = 'native_prefix_audio_words'
CONTRACT = sources().file('native_bda_audio.h')
CATALOG = 'f07691c07f9c9872a00c14b2abd59340e500a9d171f4c130e7f88a1469224e17'


def need(ok, why):
    if not ok:
        raise ValueError('BDA audio: ' + why)


def inventory(spec):
    catalog = json.dumps([ROWS, SIGNATURES], sort_keys=True, separators=(',', ':')).encode()
    need(sha256(catalog).hexdigest() == CATALOG and spec['source_sha256'] == SOURCE and
         spec['ROM_audio_API_slots'] == ROWS, 'SDK catalog')
    owners = {r['name']:r for r in spec['functions']}
    need(len(owners) == len(spec['functions']), 'duplicate provider')
    slots = sorted(ROWS, key=lambda r:r['index'])
    need(len(slots) == 30 and {r['provider'] for r in slots} == set(SIGNATURES), 'slot count')
    for i, row in enumerate(slots):
        name = row['provider']
        fn = owners.get(name)
        need(fn and int(fn['start'],0) == int(row['original_target'],0) and
             re.fullmatch(r'[A-Za-z0-9_]+\.c', fn['source']), 'provider ' + name)
        need(row['count'] == 30 and row['index'] == i and int(row['table'],0) == TABLE and
             int(row['address'],0) == TABLE+4*i, 'position ' + name)
    return slots, owners


def probe(slots):
    """Check the callable type itself. A cast in an initializer cannot bypass this."""
    lines = ['#include "native_bda_audio.h"',
             '#define ABI(expr,T) __builtin_types_compatible_p(__typeof__(expr),T)',
             '_Static_assert(ABI(native_prefix_audio_root,const struct audio_api *), "audio root");',
             '_Static_assert(sizeof(native_prefix_audio_words)==120, "audio extent");']
    for i, row in enumerate(slots):
        name, member = row['provider'], row['SDK_member']
        signature = SIGNATURES[name]
        params = ', '.join(signature['parameters']) or 'void'
        pointer = f"{signature['return']} (*)({params})"
        lines += [f'_Static_assert(ABI(&{name},{pointer}), "{name}");',
                  f'_Static_assert(ABI(native_prefix_audio_words.{member},{pointer}), "{member} type");',
                  f'_Static_assert(offsetof(struct audio_api,{member})=={i*4}, "{member} position");']
    return '\n'.join(lines)+'\n'


def compile_check(spec, compiler, jobs, *, includes=None):
    slots, owners = inventory(spec)
    tree = sources()
    units = sorted({owners[r['provider']]['source'] for r in slots})
    args = [compiler,'--target=s1c33-none-elf','-ffreestanding','-fno-builtin',
            '-fsyntax-only','-Werror','-Werror=strict-prototypes',*(includes or tree.includes)]
    subprocess.run([*args,'-x','c','-'], input=probe(slots).encode('ascii'), check=True)
    def check(unit):
        file = tree.file(unit)
        subprocess.run([*args,'-include',CONTRACT,file], check=True)
    with ThreadPoolExecutor(max_workers=jobs) as workers:
        list(workers.map(check, [*units,'prefix_storage.c','native_callbacks.c']))
    return dict(header=sha256(CONTRACT.read_bytes()).hexdigest(), catalog=CATALOG, sdk_header=RT_SHA,
                provider_units=units, entries=len(slots), declarations_checked=True)


def provider(image, sym, name):
    need(sym.name == name and sym['st_info']['bind'] == 'STB_GLOBAL' and
         sym['st_info']['type'] == 'STT_FUNC' and sym['st_size'] > 0 and
         isinstance(sym['st_shndx'], int), 'function definition ' + name)
    section = image.get_section(sym['st_shndx'])
    need(section.name == '.c_'+name and section['sh_flags'] & 6 == 6 and
         section['sh_addr'] <= sym['st_value'] and sym['st_value'] % 2 == 0 and
         sym['st_value'] + sym['st_size'] <= section['sh_addr'] + section['sh_size'],
         'code placement ' + name)


def verify_objects(spec, directory):
    """A matching declaration in an unrelated file does not establish ownership."""
    slots, owners = inventory(spec)
    grouped = {}
    for row in slots:
        name = row['provider']
        path = (directory/owners[name]['source']).with_suffix('.o')
        grouped.setdefault(path, []).append(name)
    for obj, names in grouped.items():
        with obj.open('rb') as stream:
            image = ELFFile(stream)
            need(image['e_type'] == 'ET_REL', 'provider object')
            symbols = image.get_section_by_name('.symtab')
            for name in names:
                found = symbols.get_symbol_by_name(name)
                need(found and len(found) == 1, obj.name+' missing '+name)
                provider(image, found[0], name)
    return len(grouped)


def verify(elf, body, spec):
    slots, _ = inventory(spec)
    with elf.open('rb') as stream:
        image = ELFFile(stream)
        need(image['e_type'] == 'ET_EXEC' and image.elfclass == 32 and image.little_endian,
             'linked C33 image')
        symbols = image.get_section_by_name('.symtab')
        def fields(name, section_name, start, targets):
            owned = symbols.get_symbol_by_name(name)
            need(owned and len(owned) == 1, 'unique object ' + name)
            obj = owned[0]
            size = 4*len(targets)
            sec = image.get_section_by_name(section_name)
            index = image.get_section_index(section_name)
            need(sec and sec['sh_flags'] == 2 and sec['sh_type'] == 'SHT_PROGBITS' and
                 sec['sh_addralign'] == 4 and obj['st_shndx'] == index and
                 obj['st_info']['bind'] == 'STB_GLOBAL' and obj['st_info']['type'] == 'STT_OBJECT' and
                 obj['st_value'] == start and obj['st_size'] == size, 'directory object ' + name)
            offset = start - sec['sh_addr']
            need(0 <= offset and offset + size <= sec['sh_size'], 'directory bounds ' + name)
            if start == TABLE:
                need(offset == 0 and sec['sh_size'] == size, 'audio section extent')
            data = sec.data()[offset:offset+size]
            need(data == body[start-0x2000000:start-0x2000000+size], 'installed bytes ' + name)
            source = [s for s in image.iter_sections() if s['sh_type'] in ('SHT_RELA','SHT_REL')
                      and s['sh_info'] == index]
            need(len(source) == 1 and source[0]['sh_type'] == 'SHT_RELA' and
                 source[0]['sh_link'] == image.get_section_index('.symtab'), 'relocation table ' + name)
            seen = set()
            for r in source[0].iter_relocations():
                at = r['r_offset'] - start
                if start == ROOT and not 0 <= at < size:
                    continue
                need(0 <= at < size and at%4 == 0 and at not in seen and
                     r['r_info_type'] == 2 and r['r_addend'] == 0, 'R_32 ' + name)
                expected = targets[at//4]
                target = symbols.get_symbol(r['r_info_sym'])
                value, = struct.unpack_from('<I',data,at)
                need(target.name == expected and target['st_value'] == value, 'wrong target ' + expected)
                if start == ROOT:
                    need(value == TABLE, 'wrong table address')
                else:
                    provider(image,target,expected)
                seen.add(at)
            need(len(seen) == len(targets), 'missing relocation ' + name)
            return sha256(data).hexdigest()
        root = fields(ROOT_NAME, '.native_prefix', ROOT, [TABLE_NAME])
        table = fields(TABLE_NAME, '.native_prefix_runtime_tail', TABLE, [r['provider'] for r in slots])
    return dict(entries=len(slots), root=hex(ROOT), table=hex(TABLE), relocations=1+len(slots),
                root_sha256=root, table_sha256=table)
