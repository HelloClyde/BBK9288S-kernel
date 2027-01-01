# SPDX-License-Identifier: Apache-2.0
"""Use the original USB descriptor C objects in the standalone C probe.

Identity fields are private build inputs, never replacement device IDs.
The three USB descriptor layouts include padding outside the wire lengths.
The last descriptor ends with an in-ROM pointer to the first endpoint.
"""
import struct,subprocess
from fixed_c_data_symbols import ELF32,require
import rom_fs_usb as rom

TABLES=rom.OBJECTS[9:15]
NAMES={n:a for n,a,*_ in TABLES}
EXTERNAL={n:hex(a)for n,a in NAMES.items() if n in rom.SLOTS}
REMOVE=['--remove-section='+rom.sec(n)for n in NAMES]
FILE='C-usb-descriptors.bin'
FIRST,LAST,EXPECTED=rom.HASHES[3]
BASE=rom.BASE+FIRST
SIZE=LAST-FIRST
assert BASE==0x224d848 and SIZE==300


def enabled(spec):
    import nls_probe
    if not nls_probe.enabled(spec):
        return False
    require(not NAMES.keys() & (set(spec['bindings'])|set(spec.get('imports',{}))),
            'USB descriptor objects cannot have external bindings')
    funcs={r['name']for r in spec['functions']}
    require({'native_usb_get_descriptor','native_usb_inquiry','native_usb_mode_sense'}<=funcs,
            'USB data without the associated request handlers')
    return True


def retired(previous,current):
    require(enabled(current),'missing USB profile')
    require(not NAMES.keys() & set(previous.get('imports',{})),'old USB descriptor import')
    prior=previous['bindings']
    found={n:prior[n]for n in NAMES if n in prior}
    require(not found or found==EXTERNAL,'incomplete or redirected USB bindings')
    return EXTERNAL.copy() if found else {}


def protocol(data):
    """Check endpoint, configuration and string links without publishing the contents."""
    require(len(data)==SIZE,'USB data span')
    inquiry,pages,device,strings,config,alternate=(data[a-BASE:a-BASE+n]for _,a,n,*_ in TABLES)
    require(len(inquiry)==36 and inquiry[4]+5==len(inquiry),'inquiry length')
    for index,code in enumerate((1,8,0x1b)*2):
        page=pages[12*index:12*(index+1)]
        require(len(page)==12 and page[0]==code and page[1]+2==len(page),'mode page')
    require((device[:2],device[7],device[14:18],device[18:])==
            (bytes((18,1)),64,bytes((1,2,3,1)),bytes(2)),'device descriptor')
    # Vendor, product and revision (device[8:14]) stay private and unchanged.
    for offset,wire,stored in ((0,4,4),(4,18,20),(24,82,84),(108,18,20)):
        field=strings[offset:offset+stored]
        require(field[:2]==bytes((wire,3)) and field[wire:]==bytes(stored-wire),'string layout')
        if offset:
            raw=field[2:wire]
            require(raw.decode('utf-16le').encode('utf-16le')==raw,'string encoding')
    require(config[:2]==bytes((9,2)) and config[4:6]==bytes((1,1)) and config[9:12]==bytes(3),
            'configuration header')
    require(alternate[:2]==bytes((9,4)) and alternate[4]==2 and alternate[9:12]==bytes(3),
            'interface descriptor')
    total,=struct.unpack_from('<H',config,2)
    pointer,=struct.unpack_from('<I',alternate,12)
    require(pointer==NAMES['native_usb_config_descriptor']+12,'first endpoint pointer')
    for offset,endpoint in ((12,0x81),(20,2)):
        require(struct.unpack_from('<BBBBHBB',config,offset)==(7,5,endpoint,2,64,255,0),
                'bulk endpoint record')
    require(total==config[0]+alternate[0]+config[12]+config[20]==32,'wire configuration size')
    require(rom.sha(data)==EXPECTED,'nonidentical private USB bytes')


def layout():
    return ''.join(f' {rom.sec(n)} {at:#x} : {{ KEEP(*({rom.sec(n)})) }}\n'
                   f' ASSERT(SIZEOF({rom.sec(n)}) == {size} && {n} == {at:#x}, '
                   f'"invalid fixed USB record {n}")\n' for n,at,size,*_ in TABLES)


def object_path(out):
    return out/'usb'/'native_usb_descriptors.o'


def compile_object(source,src,out,clang):
    require(rom.sha((src/'native_fs_usb_rom.h').read_bytes().replace(b'\r\n',b'\n'))==rom.HEADER,
            'USB layout header')
    raw=source.read_bytes()
    require(rom.sha(raw)==rom.SOURCE,'USB identity source')
    data=raw[64+FIRST:64+LAST]
    protocol(data)
    lines=['#include "native_fs_usb_rom.h"']
    for name,at,size,ty,suffix in TABLES:
        lines.extend(rom.object_lines(name,at,size,ty,suffix,data[at-BASE:at-BASE+size]))
    obj=object_path(out)
    obj.parent.mkdir(exist_ok=True)
    subprocess.run([clang,'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin',
                    '-fno-stack-protector','-Wall','-Wextra','-Werror','-I',src,
                    '-x','c','-','-c','-o',obj],input=('\n'.join(lines)+'\n').encode('ascii'),check=True)
    require(extract(obj,linked=False)==data,'USB C initializer')
    return obj


def extract(path,*,linked):
    elf=ELF32(path.read_bytes())
    require(elf.etype==(2 if linked else 1) and elf.flags==0,'USB ELF type')
    owned=set();data=bytearray()
    for name,at,size,*_ in TABLES:
        symbols=[s for s in elf.symbols if s['name']==name]
        sections=[s for s in elf.sections if s['name']==rom.sec(name)]
        require(len(symbols)==len(sections)==1,'USB object multiplicity '+name)
        sym=symbols[0];sec=sections[0]
        pos=at if linked else 0
        require((sym['value'],sym['size'],sym['type'],sym['bind'],sym['other'],sym['shndx'])==
                (pos,size,1,1,0,sec['index']),'USB object definition '+name)
        require((sec['type'],sec['flags'],sec['align'],sec['size'],sec['address'])==
                (1,2,4,size,pos),'USB read-only section '+name)
        require(BASE+len(data)==at,'USB descriptor gap')
        owned.add(sec['index'])
        data.extend(elf.payload(sec))
    for s in elf.sections:
        if not linked and s['flags']&2 and s['size']:
            require(s['index'] in owned,'unexpected USB section')
        if s['type'] not in (4,9):
            continue
        width=12 if s['type']==4 else 8
        require(linked and s['info'] not in owned and s['size']%width==0,'USB descriptor relocation')
        payload=elf.payload(s)
        for i in range(0,len(payload),width):
            a,=struct.unpack_from('<I',payload,i)
            require(not BASE<=a<BASE+SIZE,'relocation into USB data')
    protocol(data)
    return bytes(data)


def contract():
    return dict(file=FILE,address=hex(BASE),bytes=SIZE,sha256=EXPECTED,objects=len(TABLES))


def split(elf):
    elf.with_name(FILE).write_bytes(extract(elf,linked=True))
    return contract()


def compare(elf,metadata,full=None):
    require(metadata==contract(),'USB fragment metadata')
    data=extract(elf,linked=True)
    require(elf.with_name(FILE).read_bytes()==data==extract(object_path(elf.parent),linked=False),
            'USB object mismatch')
    if full is not None:
        require(data==full[FIRST:LAST],'USB payload differs from full link')
    return metadata

