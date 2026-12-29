"""Require the same typed ROM field references in both C probes and final images."""
import struct
from fixed_c_data_symbols import ELF32

# owner -> base, extent, alignment, field start, expected bytes, original alias,
#           exact (consumer, instruction offset) -> addend
RECORDS={
    'native_rom_clock_display':(
        0x2099016,106,2,102,bytes(255^(3<<(j*2))for j in range(4)),
        'native_gui_fb_pixel_masks',
        {('.c_native_gui_fb2_DrawPixel',76):102,
         ('.c_native_gui_fb2_DrawPixel',180):102,
         ('.c_native_gui_fb2_PutVLine',20):105}),
    'native_rom_input_resources':(
        0x2099100,568,4,560,b'button\0\0',
        'native_gui_button_class_name',
        {('.c_native_gui_button_register',4):560,
         ('.c_native_gui_button_unregister',0):560}),
    'native_rom_progress_names':(
        0x2099a2c,64,4,56,b'static\0\0',
        'native_gui_static_class_name',
        {('.c_native_gui_static_register',4):56})}

def require(condition,message):
    if not condition:raise ValueError('ROM tail: '+message)

def names(spec):
    for key,(base,_,_,_,_,old,_)in RECORDS.items():
        require(spec['bindings'].get(key)==hex(base),'missing probe alias '+key)
        require(old not in spec['bindings'] and not {key,old}&set(spec.get('imports',{})),'unexpected alias '+old)
    return set(RECORDS)

def audit(elf,probe):
    by_symbol={}
    targets={}
    for key,(base,size,align,start,payload,old,sites)in RECORDS.items():
        defs=[s for s in elf.symbols if s['name'] in (old,key)]
        require(len(defs)==1 and defs[0]['name']==key,'owner count '+key)
        owner=defs[0]
        require((owner['bind'],owner['value'],owner['other'])==(1,base,0),'owner attributes '+key)
        section='.'+key.removeprefix('native_')
        if probe:
            require((owner['type'],owner['size'],owner['shndx'])==(0,0,0xfff1),'absolute probe address '+key)
            require(not any(q['name']==section for q in elf.sections),'probe carries ROM '+section)
        else:
            require(owner['type']==1 and owner['size']==size and 0<owner['shndx']<len(elf.sections),'whole owner '+key)
            obj=elf.sections[owner['shndx']]
            require((obj['name'],obj['type'],obj['flags'],obj['address'],obj['size'],obj['align'])==
                    (section,1,2,base,size,align),'ROM section '+key)
            require(elf.payload(obj)[start:start+len(payload)]==payload,'member contents '+key)
        by_symbol[owner['table'],owner['index']]=key
        for site,offset in sites.items():
            require(site not in targets and start<=offset<start+len(payload)<=size,'ambiguous or invalid field')
            targets[site]=(key,offset)
    seen={}
    for sec in elf.sections:
        if sec['type']!=4:continue
        src=elf.sections[sec['info']]
        rows=list(struct.iter_unpack('<IIi',elf.payload(sec)))
        skip=0
        for i,(pc,info,add)in enumerate(rows):
            key=by_symbol.get((sec['link'],info>>8))
            if i<skip or not key:continue
            require(info&255==3 and rows[i+1:i+3]==[(pc+2,info+1,add),(pc+4,info+2,add)],'relocation triple')
            skip=i+3
            off=pc-src['address']
            site=(src['name'],off)
            require(site not in seen and targets.get(site)==(key,add),'unexpected use or addend')
            require(src['type']==1 and src['flags']&6==6 and 0<=off<=src['size']-6,'caller range')
            x,y,z=struct.unpack_from('<3H',elf.data,src['offset']+off)
            require(x&0xe000==y&0xe000==0xc000 and z&0xfc00==0x6c00,'EXT EXT load')
            value=((x&8191)<<19)|((y&8191)<<6)|((z>>4)&63)
            require(value==RECORDS[key][0]+add,'effective byte address')
            seen[site]=key,add
    require(seen==targets,'missing field addresses')
    return [[name,off,delta,hex(RECORDS[key][0]+delta)]for (name,off),(key,delta) in sorted(seen.items())]

def verify(full,probe):
    whole=audit(ELF32(full.read_bytes()),False)
    partial=audit(ELF32(probe.read_bytes()),True)
    require(whole==partial,'probe/full mismatch')
    return dict(result='PASS',absolute_triples=len(whole),bytes_already_counted=sum(r[1]for r in RECORDS.values()),offsets=whole)
