# SPDX-License-Identifier: Apache-2.0
"""Generate both FAT character maps for the C probe from the same rules as the full build.

The nine data objects surround the separate geometry and scan anchor.
Keep the three disjoint spans in their own files; a zero-filled gap here
would silently overwrite live data in an isolated guest.
"""
from functools import lru_cache
import struct,subprocess
from pathlib import Path

import rom_fs_usb as rom
from fixed_c_data_symbols import ELF32,require

TABLES=rom.OBJECTS[:9]
NAMES={name:addr for name,addr,*_ in TABLES}
EXTERNAL={name:hex(addr) for name,addr in NAMES.items() if name in rom.SLOTS}
FILES=('C-nls-index.bin','C-nls-oem.bin','C-nls-ucs.bin')
REMOVE=['--remove-section='+rom.sec(name) for name in NAMES]


def legacy_gui_snapshot(spec):
    # This isolated profile predates both probe data objects and still
    # imports its tables. No full profile or modified snapshot is accepted.
    if len(spec['functions'])!=1221:
        return False
    import json
    raw=json.dumps(spec,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
    return rom.sha(raw)=='4ed93d761c661d216590cd825f862c6b87ce3a4c3fa9cef5c4c61888c7003094'


def enabled(spec):
    if legacy_gui_snapshot(spec):
        return False
    functions={f['name']for f in spec['functions'] if f['source']=='fs_name_codec.c'}
    require(not NAMES.keys() & (set(spec['bindings'])|set(spec.get('imports',{}))),
            'NLS data must be defined directly in C')
    if not functions:
        return False
    require({'native_fs_oem_to_ucs','native_fs_ucs_to_oem'}<=functions,'incomplete NLS codec')
    return True


def retired(old,new):
    require(enabled(new),'missing NLS codec')
    previous=old['bindings']
    require(not NAMES.keys() & set(old.get('imports',{})),'legacy NLS import')
    seen={n:previous[n] for n in NAMES.keys() & previous.keys()}
    require(not seen or seen==EXTERNAL,'partial or redirected legacy NLS bindings')
    return EXTERNAL.copy() if seen else {}


def layout(entries):
    return ''.join(f' {rom.sec(n)} {at:#x} : {{ KEEP(*({rom.sec(n)})) }}\n'
                   f' ASSERT(SIZEOF({rom.sec(n)}) == {length} && {n} == {at:#x}, '
                   f'"bad fixed {n}")\n' for n,at,length,*_ in entries)


def object_path(out):
    return out/'nls'/'native_fs_nls.o'


def compile_object(src,out,clang):
    from resource_build import generated_nls
    header=(src/'native_fs_usb_rom.h').read_bytes().replace(b'\r\n',b'\n')
    require(rom.sha(header)==rom.HEADER,'NLS layout declarations')
    obj=object_path(out)
    obj.parent.mkdir(exist_ok=True)
    subprocess.run([clang,'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin',
                    '-fno-stack-protector','-Wall','-Wextra','-Werror','-I',src,
                    '-x','c','-','-c','-o',obj],input=generated_nls(),check=True)
    extract(obj,linked=False)
    return obj


@lru_cache(maxsize=1)
def _expected():
    return rom.nls_tables()


def extract(path,*,linked):
    """Verify nine definitions, two exact R_32 sites and all 51,260 map words."""
    elf=ELF32(path.read_bytes())
    require(elf.etype==(2 if linked else 1) and elf.flags==0,'NLS ELF mode')
    defs={};owned={};payload={};refs={}
    for name,addr,size,*_ in TABLES:
        symbols=[s for s in elf.symbols if s['name']==name]
        sections=[s for s in elf.sections if s['name']==rom.sec(name)]
        require(len(symbols)==len(sections)==1,'NLS definition '+name)
        s=symbols[0];sec=sections[0]
        at=addr if linked else 0
        require((s['value'],s['size'],s['type'],s['bind'],s['other'],s['shndx'])==
                (at,size,1,1,0,sec['index']),'NLS section-backed object '+name)
        require((sec['type'],sec['flags'],sec['align'],sec['size'],sec['address'])==
                (1,2,4,size,at),'NLS read-only section '+name)
        defs[name]=s;owned[sec['index']]=addr;payload[addr]=elf.payload(sec)
    for sec in elf.sections:
        if not linked and sec['flags']&2 and sec['size']:
            require(sec['index'] in owned,'unexpected extra NLS data')
        if sec['type'] not in (4,9):
            continue
        site=owned.get(sec['info'])
        if site is None:
            require(linked and not sec['name'].startswith(('.rela.rom_fs_nls_','.rel.rom_fs_nls_')),
                    'unowned NLS relocation')
            stride=12 if sec['type']==4 else 8
            require(sec['size']%stride==0,'NLS relocation record size')
            raw=elf.payload(sec)
            for i in range(0,sec['size'],stride):
                addr,=struct.unpack_from('<I',raw,i)
                require(not (0x2234544<=addr<0x22346bc or 0x2234798<=addr<0x224d810),
                        'foreign relocation into NLS data')
            continue
        require(site in rom.POINTERS and site not in refs,'unexpected NLS relocation site')
        dst=rom.POINTERS[site];target=defs[dst]
        require((sec['type'],sec['flags'],sec['size'],sec['align'],sec['entsize'],sec['link'])==
                (4,64,12,4,12,target['table']) and
                sec['name']=='.rela'+elf.sections[sec['info']]['name'],'NLS relocation shape')
        off,info,add=struct.unpack('<IIi',elf.payload(sec))
        require((off,info>>8,info&255,add)==(site if linked else 0,target['index'],2,0),
                'NLS R_S1C33_32 destination')
        value,=struct.unpack_from('<I',payload[site])
        require(value==(NAMES[dst] if linked else 0),'NLS pointer word')
        refs[site]=dst
        if not linked:
            payload[site]=struct.pack('<I',NAMES[dst])+payload[site][4:]
    require(refs==rom.POINTERS,'missing NLS pointer')
    expected=_expected()
    require(all(payload[a]==expected[n]for n,a in NAMES.items()),'NLS generated data mismatch')
    result={}
    for file,(first,last,stamp)in zip(FILES,rom.HASHES[:3],strict=True):
        data=b''.join(p for a,p in payload.items()if first<=a-rom.BASE<last)
        require(len(data)==last-first and rom.sha(data)==stamp,'NLS payload '+file)
        result[file]=data
    return result


def contract():
    return {name:dict(address=hex(rom.BASE+a),bytes=b-a,sha256=h)
            for name,(a,b,h) in zip(FILES,rom.HASHES[:3],strict=True)}


def split(path):
    for name,data in extract(path,linked=True).items():
        path.with_name(name).write_bytes(data)
    return contract()


def compare(path,metadata,full=None):
    require(metadata==contract(),'NLS fragments metadata')
    data=extract(path,linked=True)
    for name,value in data.items():
        require(path.with_name(name).read_bytes()==value,'changed NLS fragment '+name)
        if full is not None:
            pos=int(metadata[name]['address'],16)-rom.BASE
            require(full[pos:pos+len(value)]==value,'NLS fragment differs from full kernel '+name)
    require(data==extract(object_path(path.parent),linked=False),'NLS object and probe mismatch')
    return metadata




def names(spec):
    import usb_probe
    require(enabled(spec) and usb_probe.enabled(spec),'missing C filename or USB records')
    require(set(rom.SLOTS)==set(EXTERNAL)|set(usb_probe.EXTERNAL),'fixed data ownership')
    require(not rom.PRIVATE.intersection(set(spec['bindings'])|set(spec['imports'])),'duplicate local ownership')
    return set(rom.SLOTS)


def verify(path,body,rebuilt,probe):
    """The pinned generator checks the full ROM. Check probe ownership separately."""
    import json
    proof=rom.verify(path,body,rebuilt)
    metadata=json.loads(probe.with_suffix('.json').read_bytes())
    filenames=compare(probe,metadata['filename_tables'],rebuilt)
    image=ELF32(probe.read_bytes())
    import usb_probe
    usb=usb_probe.compare(probe,metadata['usb_descriptors'],rebuilt)
    excluded=rom.OBJECTS[15:]
    require(not {s['name']for s in image.sections}.intersection(rom.sec(k[0])for k in excluded),
            'duplicate volume/BOT probe data')
    require(not {s['name']for s in image.symbols}.intersection(k[0]for k in excluded),
            'duplicate volume/BOT probe symbol')
    proof.update(probe_bindings=0,probe_filename_tables=filenames,probe_usb_descriptors=usb)
    return proof
