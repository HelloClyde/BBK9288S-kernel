# SPDX-License-Identifier: Apache-2.0
"""Check the launcher directory emitted by the development C linker.

The profile pins ownership and the original target words. Restoring *only*
those 36 words in a private copy must reproduce the original table digests.
This checks the complete title, filename, padding, attr and icon references.
"""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import struct
import subprocess

from elftools.elf.elffile import ELFFile
from app_relocations import registry, API_SLOT, ADAPTER, APPS, STRIDE
import typed_course_apps as courses

SRC = Path(__file__).resolve().parents[1]/'src'
HEADER = SRC/'native_app_entries.h'
LAYOUTS = (
    ('ROM_builtin_app_slots', 'native_builtin_apps', '.native_apps', APPS,
     'e64521cb59c6d532e558f2bfc57f6d90a352c48a7509da8b68db32c8fe1497d0'),
    ('ROM_course_app_slots', 'native_course_apps', '.native_course_apps',
     courses.TABLE, courses.FACTORY_TABLE),
)
ALIASES = {'native_time_setup': 'native_time_settings',
           'native_system_settings': 'native_settings_RunMain'}


def need(ok, message):
    if not ok:
        raise ValueError('launcher entries: ' + message)


def providers(spec):
    apps = registry(spec)
    need(len(apps)==19 and spec['ROM_course_app_slots']==courses.selectors(),
         'unexpected course or builtin PFUN')
    need(spec['source_sha256']==courses.SOURCE_SHA256, 'input identity')
    owners = {f['name']: f for f in spec['functions']}
    need(len(owners)==len(spec['functions']) and owners.get(courses.NAME)==courses.ENTRY,
         'duplicate definition or course entry')
    names = set(apps) | {courses.NAME}
    need(len(names)==20 and not names.intersection(ALIASES), 'unexpected provider set')
    return {name: owners[name]['source'] for name in sorted(names)}


def compile_check(spec, compiler, jobs):
    units = sorted(set(providers(spec).values()))
    def check(unit):
        src = SRC/unit
        need(src.resolve(strict=True).parent==SRC, 'provider path')
        subprocess.run([compiler, '--target=s1c33-none-elf', '-ffreestanding',
                        '-fno-builtin', '-Werror', '-fsyntax-only', '-I', SRC,
                        '-include', HEADER, src], check=True)
    with ThreadPoolExecutor(max_workers=jobs) as workers:
        list(workers.map(check, units))
    return dict(source_files=units, header=sha256(HEADER.read_bytes()).hexdigest())


def verify(elf, body, spec):
    owners = providers(spec)
    with elf.open('rb') as fp:
        image = ELFFile(fp)
        need(image['e_type']=='ET_EXEC' and image['e_machine']=='EM_SE_C33' and
             image.elfclass==32 and image.little_endian, 'expected a C33 image')
        symbols = image.get_section_by_name('.symtab')
        index = image.get_section_index('.symtab')
        need(symbols and not any(symbols.get_symbol_by_name(name) for name in ALIASES),
             'remaining application alias')
        def symbol(name, section, kind):
            values = symbols.get_symbol_by_name(name)
            need(values and len(values)==1, 'missing or ambiguous symbol '+name)
            sym = values[0]
            need(sym['st_info']['bind']=='STB_GLOBAL' and sym['st_info']['type']==kind and
                 sym['st_shndx']==image.get_section_index(section) and sym['st_size']>0,
                 'symbol definition '+name)
            return sym

        targets = {}
        for name in [*owners, ADAPTER]:
            label = '.c_support' if name==ADAPTER else '.c_'+name
            proc = symbol(name, label, 'STT_FUNC')
            sec = image.get_section(proc['st_shndx'])
            addr = proc['st_value']
            need(sec['sh_flags'] & 7 == 6 and not addr%2 and
                 sec['sh_addr']<=addr<addr+proc['st_size']<=sec['sh_addr']+sec['sh_size'],
                 'function bounds '+name)
            targets[name] = addr
        need(len(set(targets.values()))==21, 'overlapping PFUN and API entry')
        need(struct.unpack_from('<I',body,API_SLOT-0x2000000)[0]==targets[ADAPTER],
             'public TimeSetup adapter')

        relocs = defaultdict(list)
        for rel in image.iter_sections():
            if rel['sh_type'] in ('SHT_REL','SHT_RELA'):
                relocs[rel['sh_info']].append(rel)
        counts = {}
        for field, name, label, addr, expected in LAYOUTS:
            rows = spec[field]
            sec = image.get_section_by_name(label)
            table = symbol(name,label,'STT_OBJECT')
            size = STRIDE*len(rows)
            need(sec and sec['sh_addr']==table['st_value']==addr and
                 sec['sh_size']==table['st_size']==size and sec['sh_flags']==2 and
                 sec['sh_type']=='SHT_PROGBITS' and sec['sh_addralign']==4,
                 'table location '+name)
            start = addr - 0x2000000
            data = bytearray(sec.data())
            need(data==body[start:start+size], 'image mismatch '+name)
            sections = relocs[table['st_shndx']]
            need(len(sections)==1 and sections[0]['sh_type']=='SHT_RELA' and
                 sections[0]['sh_link']==index and sections[0]['sh_entsize']==12 and
                 sections[0].num_relocations()==len(rows), 'relocation section '+name)
            pending = {}
            for rel in sections[0].iter_relocations():
                offset = rel['r_offset']-addr
                need(0<=offset<size and offset%STRIDE==4 and offset not in pending
                     and rel['r_info_type']==2 and rel['r_addend']==0,
                     'unexpected relocation in '+name)
                pending[offset] = symbols.get_symbol(rel['r_info_sym']).name
            for i, row in enumerate(rows):
                off = STRIDE*i+4
                owner = row['provider']
                need(pending.pop(off,None)==owner and
                     struct.unpack_from('<I',data,off)[0]==targets[owner], 'PFUN '+owner)
                struct.pack_into('<I',data,off,int(row['original_target'],16))
            need(not pending and sha256(data).hexdigest()==expected,
                 'original AppEntry fields '+name)
            counts[name] = len(rows)
    return dict(records=counts, distinct_providers=len(owners), aliases_removed=len(ALIASES),
                time_setup_adapter=ADAPTER, course_dispatch_by_filename=True)
