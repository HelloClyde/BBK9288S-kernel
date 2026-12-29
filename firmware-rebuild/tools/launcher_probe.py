# SPDX-License-Identifier: Apache-2.0
"""Link the four native launcher records into the standalone probe.

Four sparse sections stop exactly before their unrelated jump tables.
The ten pointers to category labels stay in that probe's own C code.
"""
import json
import struct
import subprocess
import launcher_owners as owner
import rom_app_data as app
from fixed_c_data_symbols import ELF32, require

PINS={
    'native_app_rom_launcher_controls':'0da4ef36c6964ca4b786a1885abfaded4131bad54847a706f7dda260185e94e3',
    'native_app_rom_launcher_files':'b818e6ed2cb900495e75964437b1a93618fcc3ecfa8994b9f242e9e96e6c32ca',
    'native_app_rom_status_labels':'92406583dc8c4eb3e163bd09b13ae1200794c3384f6a93dda8a123af080adf20',
    'native_app_rom_start_labels':'ac63920858a756d46c47d20682a569287655ac1c3ec1301b4434b6a19ac8be73',
}
HEADER='c23bef079e12c72de3c289469dc50a732c42910428134007243555c22a7551ac'
EXTERNAL={k:hex(a)for k,(a,b,count) in owner.BANKS.items()}
ROWS=tuple((k,'.'+k[7:],a,b,PINS[k]) for k,(a,b,count) in owner.BANKS.items())
REMOVE=['--remove-section='+section for key,section,a,b,h in ROWS]


def enabled(spec):
    import display_probe
    if not display_probe.enabled(spec):
        return False
    require(set(EXTERNAL)==set(PINS) and len(ROWS)==4,'launcher object set')
    require(not set(EXTERNAL)&(set(spec['bindings'])|set(spec.get('imports',{}))),
            'launcher fixed bindings')
    return True


def names(spec):
    require(enabled(spec),'launcher C ownership')
    return set(EXTERNAL)


def retired(previous,current):
    names(current)
    require(not set(EXTERNAL)&set(previous.get('imports',{})),'legacy launcher import')
    prior={n:v for n,v in previous['bindings'].items() if n in EXTERNAL}
    require(not prior or prior==EXTERNAL,'invalid prior launcher bindings')
    return prior


def layout():
    lines=[]
    for key,section,a,b,h in ROWS:
        lines.extend([f' {section} {a:#x} : {{ KEEP(*({section})) }}',
                      f' ASSERT(SIZEOF({section}) == {b-a}, "{section} extent")'])
    return '\n'.join(lines)+'\n'


def object_path(out):
    return out/'launcher'/'native_launcher_rom.o'


def compile_object(source,src,out,clang):
    raw=source.read_bytes()
    require(app.sha(raw)==app.SOURCE,'private launcher source')
    require(app.sha((src/'native_launcher_resources.h').read_bytes().replace(b'\r\n',b'\n'))==HEADER,
            'launcher structure layout')
    body=raw[64:]
    lines=['#include "native_launcher_resources.h"']
    for key,section,a,b,pin in ROWS:
        data=body[a-app.BASE:b-app.BASE]
        require(app.REGIONS.count((a,b,section))==1 and app.sha(data)==pin,'launcher source '+key)
        r=app.Reader(data)
        extra,kind,value=app.components(section.removeprefix('.app_rom_'),r,a)
        require(r.pos==b-a and kind=='GuiBank_'+section[9:],'launcher field layout '+key)
        lines.append(extra[extra.index('_Static_assert('):])
        lines.append(f'__attribute__((used,aligned(4),section("{section}"))) const struct {kind} {key}={value};')
        lines.append(f'_Static_assert(sizeof({key})=={b-a},"{key} extent");')
    obj=object_path(out)
    obj.parent.mkdir(exist_ok=True)
    subprocess.run([clang,'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin',
                    '-fno-stack-protector','-Wall','-Wextra','-Werror','-I',src,
                    '-x','c','-','-c','-o',obj],input=('\n'.join(lines)+'\n').encode('ascii'),check=True)
    extract(obj,linked=False)
    return obj


def extract(path,*,linked,full=False):
    elf=ELF32(path.read_bytes())
    require(elf.etype==(2 if linked else 1) and elf.flags==0,'launcher object type')
    records={}
    indices=set()
    for key,section,a,b,pin in ROWS:
        syms=[s for s in elf.symbols if s['name']==key]
        sections=[s for s in elf.sections if s['name']==section]
        require(len(syms)==len(sections)==1,'launcher provider '+key)
        x=syms[0];s=sections[0];pos=a if linked else 0
        require((s['type'],s['flags'],s['align'],s['address'],s['size'])==(1,2,4,pos,b-a),
                'launcher section '+key)
        require((x['name'],x['type'],x['bind'],x['other'],x['shndx'],x['size'],x['value'])==
                (key,1,1,0,s['index'],b-a,pos),'launcher symbol '+key)
        data=elf.payload(s)
        require(app.sha(data)==pin,'launcher payload '+key)
        records[key]=data;indices.add(s['index'])
    for s in elf.sections:
        if not linked and s['size'] and s['flags']&2:
            require(s['index'] in indices,'unexpected launcher data')
        if not full:
            require(s['name'] not in app.GAPS,'retired ROM branch table')
        if s['type'] in (4,9):
            require(linked and s['info'] not in indices,'launcher record relocation')
            width=12 if s['type']==4 else 8
            payload=elf.payload(s)
            require(len(payload)%width==0,'incomplete launcher relocation')
            for i in range(0,len(payload),width):
                pos,=struct.unpack_from('<I',payload,i)
                require(not any(a<=pos<b for _,n,a,b,h in ROWS),'embedded launcher pointer')
    # Apply the full target/object checks to probes too, including 46 EXT
    # address triples and the ten C pointers in exactly their original order.
    refs=owner.audit(elf,False) if linked else {}
    return records,refs


def contract():
    return {key:dict(address=hex(a),bytes=b-a,file='C-'+section[1:]+'.bin',sha256=h)
            for key,section,a,b,h in ROWS}


def split(elf):
    records,_=extract(elf,linked=True)
    for key,metadata in contract().items():
        elf.with_name(metadata['file']).write_bytes(records[key])
    return contract()


def compare(elf,metadata,body=None):
    require(metadata==contract(),'launcher fragment metadata')
    records,refs=extract(elf,linked=True)
    for key,section,a,b,h in ROWS:
        require(elf.with_name(metadata[key]['file']).read_bytes()==records[key],'launcher fragment '+key)
        if body is not None:
            require(body[a-app.BASE:b-app.BASE]==records[key],'launcher image '+key)
    return records,refs


def verify(full,probe):
    metadata=json.loads(probe.with_suffix('.json').read_bytes())['launcher_fields']
    data,refs=compare(probe,metadata)
    require((data,refs)==extract(full,linked=True,full=True),'launcher probe/full match')
    return dict(result='PASS',objects=len(refs),category_data_pointers=10,
                absolute_triples=sum(map(len,refs.values())),bytes_already_counted=sum(map(len,data.values())),
                offsets=refs,probe_bindings=0,launcher_fields=metadata)
