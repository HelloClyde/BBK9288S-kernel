"""Check the standalone FS/USB data object and its linked image without a factory KNL.

Call verify_object(obj_bytes) before LLD. Call verify_image(output_elf_bytes,
knl_bytes) after LLD with --emit-relocs. The firmware tools directory supplies
the bounded pure-Python ELF32 reader. These checks complement a whole-bundle
digest and whole-image verification.
"""
from hashlib import sha256
from struct import pack, unpack, unpack_from
from fixed_c_data_symbols import ELF32

# Only the 16 owned data sections. The old 364-byte BOT switch is absent.
OBJECTS = {
    'fs_nls_ucs_header': (0x2234544,20), 'fs_nls_ucs_count': (0x2234558,4),
    'fs_nls_ucs_ranges': (0x223455c,160), 'fs_nls_ucs_reserved': (0x22345fc,8),
    'fs_nls_oem_header': (0x2234604,20), 'fs_nls_oem_count': (0x2234618,4),
    'fs_nls_oem_ranges': (0x223461c,160), 'fs_nls_oem_data': (0x2234798,47880),
    'fs_nls_ucs_data': (0x22402a0,54640), 'usb_inquiry_data': (0x224d848,36),
    'usb_mode_pages': (0x224d86c,72), 'usb_device_descriptor': (0x224d8b4,20),
    'usb_string_descriptors': (0x224d8c8,128), 'usb_config_descriptor': (0x224d948,28),
    'usb_alternate_descriptors': (0x224d964,16), 'volume_template': (0x224d974,4128)
}
TARGETS = {'fs_nls_ucs_header':'fs_nls_ucs_data','fs_nls_oem_header':'fs_nls_oem_data'}
# SHA-256 of the actual data after applying the two absolute words.
RANGES = {
    (0x2234544,0x22346bc):'11eb04e8130585ff7f91964329f996c6907727841cab1e168e385e2720dbfbff',
    (0x2234798,0x22402a0):'29a8b8d7d85b1137d8eb3a1055d828aef4a51afc62aa20d4eac36115ff1dfb5c',
    (0x22402a0,0x224d810):'02127fcbc847ebea41c00ba0e20fa029b642b8a68daebfc6ed8787e0785b9eee',
    (0x224d848,0x224d974):'26c92dddf38e987062c19ed00f6dec4bfe17d77ec145e45a6c2385dfb851d0d7',
    (0x224d974,0x224e994):'91b7ff8b4aac262311182858d3d2616e85fb946ca26653ff2cd114bda1550e61'
}

def require(ok,why):
    if not ok:
        raise ValueError('standalone FS/USB: '+why)

def check(elf,knl):
    linked = knl is not None
    require(elf.etype == (2 if linked else 1) and elf.flags==0, 'ELF mode')
    if not linked:
        require(not elf.entry and not elf.phnum,'unexpected executable object')
    names = {'.rom_'+key:key for key in OBJECTS}
    symbols = {'native_'+key:key for key in OBJECTS}
    owners,defs,payload,refs = {},{},{},{}
    for sec in elf.sections:
        key = names.get(sec['name'])
        if key is None:
            require(sec['name']!='.rom_old_usb_bot','legacy BOT section')
            if not linked:
                require(not (sec['flags']&2 and sec['size']),'foreign allocatable bytes')
            continue
        base,size = OBJECTS[key]
        expect = base if linked else 0
        require(key not in payload and (sec['type'],sec['flags'],sec['address'],
                 sec['align'],sec['size'])==(1,2,expect,4,size),'bad section '+key)
        owners[sec['index']] = key
        payload[key] = elf.payload(sec)
    require(set(payload)==set(OBJECTS),'missing data')
    for sym in elf.symbols:
        key = symbols.get(sym['name'])
        if key is None:
            require(sym['name']!='native_old_usb_bot','legacy BOT symbol')
            if not linked:
                require(sym['bind']==0 and sym['type'] in (0,4),'unexpected symbol')
            continue
        base,size = OBJECTS[key]
        require(key not in defs and owners.get(sym['shndx'])==key and
                (sym['value'],sym['size'],sym['type'],sym['bind'],sym['other'])==
                (base if linked else 0,size,1,1,0),'symbol ownership '+key)
        defs[key] = sym
    require(set(defs)==set(OBJECTS),'missing symbols')
    for s in elf.sections:
        if s['type'] not in (4,9):
            continue
        key = owners.get(s['info'])
        if linked and key is None:
            require(not any(s['name'].removeprefix(prefix) in names for prefix in ('.rel','.rela')),
                    'mismatched sh_info')
            width=12 if s['type']==4 else 8
            require(s['size']%width==0,'malformed linked relocation records')
            raw=elf.payload(s)
            for at in range(0,len(raw),width):
                address=unpack_from('<I',raw,at)[0]
                require(not any(start<=address<end for start,end in RANGES),
                        'foreign relocation targets FS/USB data')
            continue
        require(key in TARGETS and key not in refs and s['name']=='.rela.rom_'+key,
                'unexpected or duplicate relocation section')
        dst = TARGETS[key]
        where = OBJECTS[key][0]
        dest,size = OBJECTS[dst]
        require((s['type'],s['flags'],s['size'],s['align'],s['entsize'])==(4,64,12,4,12)
                and s['link']==defs[dst]['table'] and elf.sections[s['link']]['type']==2,
                'not a single SHT_RELA '+key)
        offset,info,addend = unpack('<IIi',elf.payload(s))
        require((offset,info>>8,info&255,addend)==
                (where if linked else 0,defs[dst]['index'],2,0),'bad R_S1C33_32 '+key)
        address,n,rw,ww,layout = unpack('<5I',payload[key])
        mode,count = (1,7) if key=='fs_nls_ucs_header' else (2,2)
        require((address,n,rw,ww,layout)==(dest if linked else 0,size,2,2,mode) and
                payload[key.replace('_header','_count')]==pack('<I',count),'bad NLS fields '+key)
        refs[key] = dict(site=hex(where),target='native_'+dst,value=hex(dest),
                         object_bytes=size,record_bytes=12,write_bytes=4,addend=0,
                         offset=hex(offset),type=2,symbol_index=info>>8)
        if not linked:
            payload[key] = pack('<I',dest)+payload[key][4:]
    require(set(refs)==set(TARGETS),'missing NLS relocation')
    for (first,end),expected in RANGES.items():
        block = b''.join(payload[k] for k,(a,n) in OBJECTS.items() if first<=a<end)
        require(len(block)==end-first and sha256(block).hexdigest()==expected,'data '+hex(first))
        if linked:
            require(knl[64+first-0x2000000:64+end-0x2000000]==block,'KNL '+hex(first))
    if linked:
        require(knl[64+0x24e9d4:64+0x24eb40]==bytes(364),'legacy BOT space')
    return dict(sections=len(payload),bytes=sum(map(len,payload.values())),relocations=refs,
                materialized_sha256=sha256(b''.join(payload[key] for key in OBJECTS)).hexdigest())

def verify_object(data):
    return check(ELF32(data),None)

def verify_image(data,knl):
    return check(ELF32(data),knl)
