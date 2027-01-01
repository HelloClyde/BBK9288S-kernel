# SPDX-License-Identifier: Apache-2.0
"""The C probe uses the same three clock/control objects as the full ROM.

Use only real fields and type declarations. None of the retired jump tables
are compiled into the probe. Keep the gaps unallocated in both layouts.
"""
import json
import struct
import subprocess
import clock_owner as clock
import rom_tail as rom
from fixed_c_data_symbols import ELF32, require

ROWS=tuple(row for row in rom.REGIONS if 'native_'+row[1] in clock.RECORDS)
EXTERNAL={'native_'+n:hex(a)for _,n,_,a,b,h in ROWS}
OLD={row[5] for row in clock.RECORDS.values()}
REMOVE=['--remove-section=.'+n for _,n,_,_,_,_ in ROWS]


def enabled(spec):
    import usb_probe
    if not usb_probe.enabled(spec):
        return False
    require(set(EXTERNAL)==set(clock.RECORDS) and len(ROWS)==3,'clock object set')
    require(not (set(EXTERNAL)|OLD)&(set(spec['bindings'])|set(spec.get('imports',{}))),
            'clock/display fixed aliases')
    return True


def names(spec):
    require(enabled(spec),'clock C ownership')
    return set(EXTERNAL)


def retired(previous,current):
    names(current)
    require(not (set(EXTERNAL)|OLD)&set(previous.get('imports',{})),'legacy clock import')
    prior={n:v for n,v in previous['bindings'].items() if n in EXTERNAL or n in OLD}
    require(not prior or prior==EXTERNAL,'invalid prior clock bindings')
    return prior


def layout():
    lines=[]
    for _,name,_,a,b,h in ROWS:
        lines.extend([f' .{name} {a:#x} : {{ KEEP(*(.{name})) }}',
                      f' ASSERT(SIZEOF(.{name}) == {b-a}, "{name} extent")'])
    return '\n'.join(lines)+'\n'


def object_path(out):
    return out/'clock'/'native_display_records.o'


def compile_object(source,src,out,clang):
    # Use exactly the full image's declarations and the same private input.
    source_lines=rom.declaration_source(source,src,omit_jump_tables=True).splitlines()
    require(source_lines[0]==b'#include "native_rom_tail.h"','clock header')
    lines=[source_lines[0]]
    for _,name,kind,a,b,h in ROWS:
        marker=f' const struct {kind} native_{name}='.encode('ascii')
        definitions=[line for line in source_lines[1:] if marker in line]
        require(len(definitions)==1 and not name.startswith('old_'),'clock input '+name)
        lines+=definitions
    obj=object_path(out)
    obj.parent.mkdir(exist_ok=True)
    subprocess.run([clang,'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin',
                    '-fno-stack-protector','-Wall','-Wextra','-Werror','-I',src,
                    '-x','c','-','-c','-o',obj],input=b'\n'.join(lines)+b'\n',check=True)
    extract(obj,linked=False)
    return obj


def extract(path,*,linked,full=False):
    elf=ELF32(path.read_bytes())
    require(elf.etype==(2 if linked else 1) and elf.flags==0,'clock object type')
    records={}
    indices=set()
    for _,name,kind,a,b,pin in ROWS:
        symbol='native_'+name
        address,size,alignment,offset,field,old,readers=clock.RECORDS[symbol]
        require(address==a and b-a==size,'clock model extent')
        syms=[s for s in elf.symbols if s['name'] in (symbol,old)]
        sections=[s for s in elf.sections if s['name']=='.'+name]
        require(len(syms)==len(sections)==1,'clock provider '+name)
        x=syms[0];s=sections[0];pos=a if linked else 0
        require((s['type'],s['flags'],s['align'],s['address'],s['size'])==(1,2,alignment,pos,size),
                'clock section '+name)
        require((x['name'],x['type'],x['bind'],x['other'],x['shndx'],x['size'],x['value'])==
                (symbol,1,1,0,s['index'],size,pos),'clock symbol '+name)
        data=elf.payload(s)
        require(rom.sha(data)==pin and data[offset:offset+len(field)]==field,'clock payload '+name)
        records[name]=data;indices.add(s['index'])
    for s in elf.sections:
        if not linked and s['size'] and s['flags']&2:
            require(s['index'] in indices,'unexpected clock data')
        if not full:
            require(s['name'] not in rom.GAPS,'retired ROM branch table')
        if s['type'] in (4,9):
            require(linked and s['info'] not in indices,'clock record relocation')
            width=12 if s['type']==4 else 8
            payload=elf.payload(s)
            require(len(payload)%width==0,'incomplete clock relocation')
            for i in range(0,len(payload),width):
                pos,=struct.unpack_from('<I',payload,i)
                require(not any(a<=pos<b for _,n,t,a,b,h in ROWS),'embedded clock pointer')
    # The original audit's non-ABS branch checks STT_OBJECT and the precise
    # effective addresses of the two pixel paths and four other call sites.
    refs=clock.audit(elf,False) if linked else []
    return records,refs


def contract():
    return {n:dict(address=hex(a),bytes=b-a,file='C-'+n+'.bin',sha256=h)
            for _,n,_,a,b,h in ROWS}


def split(elf):
    records,_=extract(elf,linked=True)
    for name,metadata in contract().items():
        elf.with_name(metadata['file']).write_bytes(records[name])
    return contract()


def compare(elf,metadata,body=None):
    require(metadata==contract(),'clock fragment metadata')
    records,refs=extract(elf,linked=True)
    for _,name,_,a,b,h in ROWS:
        require(elf.with_name(metadata[name]['file']).read_bytes()==records[name],'clock fragment '+name)
        if body is not None:
            require(body[a-rom.BASE:b-rom.BASE]==records[name],'clock image '+name)
    return records,refs


def verify(full,probe):
    metadata=json.loads(probe.with_suffix('.json').read_bytes())['clock_fields']
    data,refs=compare(probe,metadata)
    require((data,refs)==extract(full,linked=True,full=True),'clock probe/full match')
    return dict(result='PASS',absolute_triples=len(refs),bytes_already_counted=sum(map(len,data.values())),
                offsets=refs,probe_bindings=0,clock_fields=metadata)
