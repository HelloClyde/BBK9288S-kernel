# SPDX-License-Identifier: Apache-2.0
"""Bind two byte-wide peripheral views without allocating RAM or ROM.

The named externs are intentional. Converting the USB reads to a single
cached integer address changes the fixed 158-byte request handler.
"""
import hashlib
import json
from pathlib import Path
from source_tree import sources
import re
import struct

from fixed_c_data_symbols import ELF32, require

LIGHT = 'native_backlight_port'
USB = 'native_usb_ports'
PORTS = ((LIGHT, 'BBK_BACKLIGHT_PORT_ADDRESS', 0x402d9, 1),
         (USB, 'BBK_USB_PORTS_ADDRESS', 0x1000000, 160))
# Original entry length, owning peripheral, function-relative EXT position,
# and the byte lane used by each EXT / EXT / LD.W address materialization.
READERS = {
    'native_backlight_set': (32, LIGHT, ((0,0),)),
    'native_backlight_get': (16, LIGHT, ((0,0),)),
    'native_usb_get_max_lun': (158, USB, ((0,48),(36,51),(48,50),(60,53),
                                         (72,55),(84,54),(96,52))),
    'native_usb_decode_cbw': (224, USB, ((132,37),)),
}


def addresses():
    header = sources().file('native_mmio_ports.h')
    text = header.read_text(encoding='ascii')
    result = {}
    for name, macro, expected, size in PORTS:
        values = re.findall(r'^#define[ \t]+'+macro+r'[ \t]+(0x[0-9a-fA-F]+)u$', text, re.M)
        require(len(values)==1 and int(values[0],16)==expected, 'physical port '+macro)
        result[name] = hex(int(values[0],16))
    require(hashlib.sha256(text.encode('ascii')).hexdigest()=='4920606818d151afc190edd9a3e1c56155ff1e9ccbd2dad2e200e8239981a9ad',
            'MMIO type or width contract changed')
    return result


def active(spec):
    # Two isolated historical test inputs still contain the earlier views.
    if len(spec['functions']) in (4,1221):
        raw = json.dumps(spec,sort_keys=True,separators=(',',':')).encode('ascii')
        require(hashlib.sha256(raw).hexdigest() in (
            '08aa4e57768a369549ec5a6c0f6dcbddad0d0952646c7cd774f88d5487c541b9',
            '4ed93d761c661d216590cd825f862c6b87ce3a4c3fa9cef5c4c61888c7003094'),
            'unexpected historical MMIO snapshot')
        return False
    require(READERS.keys() <= {f['name'] for f in spec['functions']},
            'missing MMIO consumer')
    for key in ('bindings','imports'):
        entries = spec.get(key,{})
        for name, macro, base, size in PORTS:
            require(name not in entries and name not in entries.values(), 'MMIO override '+name)
            for value in entries.values():
                if isinstance(value,str) and re.fullmatch(r'0[xX][0-9a-fA-F]+|[0-9]+',value):
                    require(not base<=int(value,0)<base+size,'MMIO alias '+value)
    return True


def bindings(spec):
    if not active(spec):
        return spec['bindings']
    views = addresses()
    # Keep even the order of the original linker symbols.
    return {LIGHT:views[LIGHT], **spec['bindings'], USB:views[USB]}


def legacy(base,spec):
    require(active(spec),'current system profile required')
    views = addresses()
    old = base['bindings']
    require(not views.keys() & base.get('imports',{}).keys(),'old port in imports')
    if not views.keys() & old.keys():
        return {}
    require(all(old.get(k)==v for k,v in views.items()),'partial or moved legacy ports')
    return views


def verify(path,script):
    e = ELF32(path.read_bytes())
    views = addresses()
    text = script.read_text(encoding='utf8')
    require(e.etype==2 and e.phnum and e.phentsize==32,'MMIO needs linked ELF32')
    by_name = {}
    for s in e.symbols:
        name = s['name']
        if name in views or name in READERS:
            require(name not in by_name,'ambiguous MMIO symbol '+name)
            by_name[name] = s
    require(by_name.keys()==(views.keys()|READERS.keys()),'incomplete MMIO owner set')
    ids = {}
    for name,macro,base,size in PORTS:
        assignments = re.findall(r'^[ \t]*'+name+r'[ \t]*=.*$',text,re.M)
        require(assignments==[name+' = '+views[name]+';'],'MMIO linker script '+name)
        s = by_name[name]
        require((s['value'],s['size'],s['bind'],s['type'],s['other'],s['shndx'])==
                (base,0,1,0,0,0xfff1),'MMIO must stay absolute '+name)
        ids[(s['table'],s['index'])] = name
        for sec in e.sections:
            if sec['flags']&2 and sec['size']:
                a = sec['address']
                require(a>=base+size or a+sec['size']<=base,'MMIO section overlap '+name)
        for i in range(e.phnum):
            kind,_,va,pa,_,length,_,_ = struct.unpack_from('<8I',e.data,e.phoff+i*32)
            if kind==1 and length:
                for a in (va,pa):
                    require(a>=base+size or a+length<=base,'MMIO load segment overlap '+name)
    expected = []
    reports = {}
    for fn,(length,port,sites) in READERS.items():
        s = by_name[fn]
        sec = e.sections[s['shndx']]
        require(s['type']==2 and s['bind']==1 and s['size']==length and
                sec['flags']&6==6 and sec['type']==1 and sec['name']=='.c_'+fn and
                sec['address']==s['value'] and sec['size']==length,'MMIO consumer '+fn)
        code = e.payload(sec)
        reads = []
        for offset,lane in sites:
            dest = int(views[port],16)+lane
            x,y,z = struct.unpack_from('<3H',code,offset)
            require((x,y,z & 0xfff0)==(0xc000|(dest>>19),0xc000|((dest>>6)&8191),
                                      0x6c00|((dest&63)<<4)),'MMIO instruction '+fn)
            for i in range(3):
                expected.append((sec['index'],s['value']+offset+2*i,3+i,port,lane))
            reads.append(dict(offset=offset,lane=lane,address=hex(dest),register=z&15))
        reports[fn]=dict(bytes=length,pc=hex(s['value']),port=port,access=reads)
    actual = []
    for sec in e.sections:
        if sec['type'] not in (4,9):
            continue
        require(sec['type']==4 and sec['entsize']==12,'expected explicit ELF32 addends')
        for pc,info,add in struct.iter_unpack('<IIi',e.payload(sec)):
            port = ids.get((sec['link'],info>>8))
            if port:
                actual.append((sec['info'],pc,info&255,port,add))
    require(sorted(actual)==sorted(expected),'MMIO relocation provenance')
    return dict(views=views,consumers=reports,absolute_triples=len(expected)//3,allocated=0)
