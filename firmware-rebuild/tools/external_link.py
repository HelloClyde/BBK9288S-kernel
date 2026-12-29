# SPDX-License-Identifier: Apache-2.0
"""Add standard C33 ELF relocations to one verified, opaque external object.

Consumes the existing audited linker manifest and C symbol table. Does not
infer instructions, data, target symbols or new calls from the external code.
The external module is neither C source nor a substitute for its recovery.
"""
from io import BytesIO
import json
import struct
from hashlib import sha256
from pathlib import Path
from elftools.elf.elffile import ELFFile
import provider_interface

SECTION = provider_interface.EXTERNAL
ORIGIN = 0x2065ad6
SIZE = 3186
CONTRACT = 'e51c181579609c35d577a215a108a99e9423622c3033f9a5ab0055179db46654'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def signature(rows):
    return digest(json.dumps(rows, separators=(',', ':')).encode('ascii'))


def references(report, profile, elf):
    """Only consume the fixed, published compilation records of direct C targets."""
    require(report['result']=='PASS' and report['input_sha256']==profile['source_sha256'],
            'build or source identity')
    names = {x['name'] for x in profile['functions']}
    by_address = {}
    for sym in elf.get_section_by_name('.symtab').iter_symbols():
        if sym.name in names and sym['st_info']['type']=='STT_FUNC':
            addr = sym['st_value']
            require(addr not in by_address and isinstance(sym['st_shndx'], int), 'C definition')
            by_address[addr] = sym.name
    require(len(names)==len(by_address)==2622, 'C entry count')
    rows = []
    for rec in report['relocations']:
        address = int(rec['address'],16)
        if address >= ORIGIN+SIZE or address+rec['bytes']<=ORIGIN:
            continue
        kind = rec['kind']
        require(rec['bytes']==6 and ORIGIN<=address<=ORIGIN+SIZE-6 and not address%2,
                'external relocation extent')
        name = by_address.get(int(rec['new_target'],16))
        require(name and kind in ('relative_transfer','code_address_constructor'),
                'external reference type')
        rows.append((address-ORIGIN, kind, name))
    rows.sort()
    require(len(rows)==135 and signature(rows)==CONTRACT, 'unexpected external reference manifest')
    return rows


ALIAS = '__bbk_import_abs26_hi'
def externals(rows):
    # A 26-bit address is stored in two EXT words. The low six bits
    # of the following instruction are not part of that address.
    require(signature(rows)==CONTRACT, 'external references')
    name, = [n for _,k,n in rows if k=='code_address_constructor']
    return ['--defsym='+ALIAS+'=('+name+'<<6)']


def relocatable(blob, rows):
    """Retain the input .text section verbatim. Add only RELA and ELF metadata."""
    require(signature(rows)==CONTRACT, 'unknown C ABI reference set')
    elf = ELFFile(BytesIO(blob))
    require(elf.elfclass==32 and elf.little_endian and elf['e_type']=='ET_REL'
            and elf['e_machine']=='EM_SE_C33' and elf['e_flags']==0
            and elf.num_sections()==3 and elf.num_segments()==0, 'external object format')
    code = elf.get_section(2)
    require(elf.get_section(1)['sh_type']=='SHT_STRTAB' and code.name==SECTION
            and code['sh_type']=='SHT_PROGBITS' and code['sh_addr']==0
            and code['sh_flags']==6 and code['sh_size']==SIZE and code['sh_addralign']==1
            and code['sh_offset']==52, 'external section shape')
    data = bytearray(blob[:52+SIZE])
    strings = bytearray(b'\0')

    def intern(name):
        offset = len(strings)
        strings.extend(name.encode('ascii')+b'\0')
        return offset

    section_names = [intern(s) for s in ('.strtab',SECTION,'.symtab','.rela'+SECTION)]
    symbols = bytearray(16)
    indexes = {}
    for name in sorted({r[2] for r in rows}|{ALIAS}):
        indexes[name] = len(symbols)//16
        symbols.extend(struct.pack('<IIIBBH', intern(name),0,0,0x10,0,0))
    rela = bytearray()
    for offset, kind, name in rows:
        first = 7 if kind=='relative_transfer' else 3
        if first==3:
            require(struct.unpack_from('<H',code.data(),offset+4)[0]&0xff00==0x2200, 'expected EXT26 form')
            name = ALIAS
        for part in range(3 if first==7 else 2):
            info = indexes[name]<<8 | (first+part)
            rela.extend(struct.pack('<IIi', offset+part*2, info, 0))
    str_pos = len(data)
    data.extend(strings)
    data.extend(bytes(-len(data)%4))
    sym_pos = len(data)
    data.extend(symbols)
    rel_pos = len(data)
    data.extend(rela)
    shoff = len(data)
    data.extend(bytes(40))
    for no, fields in enumerate(((3,0,str_pos,len(strings),0,0,1,0),
                                  (1,6,52,SIZE,0,0,1,0),
                                  (2,0,sym_pos,len(symbols),1,1,4,16),
                                  (4,64,rel_pos,len(rela),3,2,4,12))):
        st,flags,pos,n,link,info,align,entry = fields
        data.extend(struct.pack('<10I',section_names[no],st,flags,0,pos,n,link,info,align,entry))
    struct.pack_into('<I',data,32,shoff)
    struct.pack_into('<HHH',data,46,40,5,1)
    check = ELFFile(BytesIO(data))
    require(check.get_section(2).data()==code.data() and check.get_section(4).num_relocations()==404,
            'external payload identity')
    return bytes(data)


def verify_link(linked, body, rows, symbols, external):
    """Check every linker-owned field and all untouched external bytes."""
    from native_flow import displacement
    require(signature(rows)==CONTRACT, 'external ABI')
    original = ELFFile(BytesIO(external.read_bytes())).get_section_by_name(SECTION).data()
    emitted = linked.get_section_by_name(SECTION).data()
    require(emitted==body[ORIGIN-0x2000000:ORIGIN-0x2000000+SIZE], 'loaded external section')
    cursor = 0
    for off, kind, name in rows:
        require(cursor<=off and emitted[cursor:off]==original[cursor:off], 'unrelated external change')
        h,m,word = struct.unpack_from('<3H',emitted,off)
        old = struct.unpack_from('<H',original,off+4)[0]
        require(h & 0xe000 == m & 0xe000 == 0xc000, 'relocation prefix')
        if kind=='relative_transfer':
            require(word & 0xfe00 == old & 0xfe00, 'branch form')
            addr = ORIGIN+off+4+displacement(word,(h&8191,m&8191))
        else:
            require(word==old, 'EXT26 form')
            addr = ((h&8191)<<13)|(m&8191)
        require(addr==symbols[name], 'external symbol resolution')
        cursor = off+6
    require(emitted[cursor:]==original[cursor:], 'unrelated external tail')

def exports(profile):
    """Use only the two named imports that already have audited callers."""
    known = {name: hex(addr) for name, (_, _, addr) in provider_interface.PROVIDERS.items()}
    require(profile['imports'] == known, 'unexpected provider ABI')
    return {name: int(address, 16)-ORIGIN for name, address in known.items()}


def verify_object(before, after, profile):
    """Permit only the addition of two section-defined function symbols."""
    old = ELFFile(BytesIO(before))
    new = ELFFile(BytesIO(after))
    need = require
    for elf in (old, new):
        need(elf.elfclass == 32 and elf.little_endian and elf['e_type'] == 'ET_REL'
             and elf['e_machine'] == 'EM_SE_C33' and elf['e_flags'] == 0 and elf.num_segments() == 0,
             'provider ELF identity')
        need([s.name for s in elf.iter_sections()] ==
             ['', '.strtab', SECTION, '.symtab', '.rela'+SECTION], 'provider section order')
        need(elf.get_section(2)['sh_size'] == SIZE and elf.get_section(2)['sh_flags'] == 6
             and elf.get_section(2)['sh_type'] == 'SHT_PROGBITS'
             and elf.get_section(2)['sh_addr'] == 0, 'provider object text')
        need(elf.get_section(4)['sh_link'] == 3 and elf.get_section(4)['sh_info'] == 2
             and elf.get_section(4).num_relocations() == 404, 'provider references')
    for idx in (2, 4):
        need(old.get_section(idx).data() == new.get_section(idx).data(), 'provider bytes or references changed')
    def symbols(elf):
        return [(s.name,s['st_value'],s['st_size'],s['st_info']['bind'],s['st_info']['type'],
                 s['st_other']['visibility'],s['st_shndx']) for s in elf.get_section(3).iter_symbols()]
    original = symbols(old)
    expected = exports(profile)
    need(not set(expected).intersection(s[0] for s in original), 'provider already defined')
    added = [(name,off,0,'STB_GLOBAL','STT_FUNC','STV_DEFAULT',2) for name,off in expected.items()]
    need(symbols(new) == original+added, 'wrong provider exports')


def define_object(tc, source, out, profile):
    """Mark public entries without altering the opaque object's implementation."""
    import subprocess
    dest = out/'provider.o'
    require(not dest.exists(), 'provider output exists')
    options = ['--add-symbol='+name+'='+SECTION+':'+hex(at)+',function,global'
               for name, at in exports(profile).items()]
    subprocess.run([tc/'llvm-objcopy.exe', *options, source, dest], check=True)
    verify_object(source.read_bytes(), dest.read_bytes(), profile)
    return dest


def replace_absolute_imports(script, profile):
    for name in exports(profile):
        address = profile['imports'][name]
        line = '\n'+name+' = '+address+';\n'
        require(script.count(line) == 1, 'provider assignment '+name)
        assertion = '\nASSERT('+name+' == '+address+', "unexpected provider location '+name+'")\n'
        script = script.replace(line, assertion)
    return script
