"""Verify full-link launcher ROM references and the separate C-only probe aliases."""
import struct
from fixed_c_data_symbols import ELF32

# start, end, S1C33 absolute references in the pinned toolchain
BANKS={
    'native_app_rom_launcher_controls':(0x21e5828,0x21e583c,1),
    'native_app_rom_launcher_files':(0x21e5864,0x21e5998,22),
    'native_app_rom_status_labels':(0x21e59c0,0x21e5a0c,8),
    'native_app_rom_start_labels':(0x21e5a2c,0x21e5afc,15),
}
def require(condition,reason):
    if not condition:raise ValueError('launcher records: '+reason)
def names(spec):
    for k,(a,_,_)in BANKS.items():
        require(spec['bindings'].get(k)==hex(a) and k not in spec.get('imports',{}),'probe binding '+k)
    return set(BANKS)
def audit(elf,probe):
    pairs={(s['table'],s['index']):s for s in elf.symbols}
    uses={key:[] for key in BANKS}
    split=any(sec['name']=='.ro_support' for sec in elf.sections)
    table_section='.ro_support' if split else '.c_support'
    table=[]
    for k,(a,b,_)in BANKS.items():
        defs=[s for s in elf.symbols if s['name']==k]
        require(len(defs)==1,'symbol '+k)
        sym=defs[0]
        section='.'+k.removeprefix('native_')
        require(sym['bind']==1 and sym['value']==a and not sym['other'],'symbol value '+k)
        if probe:
            require((sym['type'],sym['size'],sym['shndx'])==(0,0,0xfff1),'probe ABS '+k)
            require(not any(q['name']==section for q in elf.sections),'probe data '+k)
        else:
            require((sym['type'],sym['size'])==(1,b-a) and 0<sym['shndx']<len(elf.sections),'C object '+k)
            obj=elf.sections[sym['shndx']]
            require((obj['name'],obj['type'],obj['flags'],obj['address'],obj['size'],obj['align'])==
                    (section,1,2,a,b-a,4),'read-only owner '+k)
    for sec in elf.sections:
        if sec['type']!=4:continue
        src=elf.sections[sec['info']]
        rows=list(struct.iter_unpack('<IIi',elf.payload(sec)))
        next_expected=0
        for idx,(at,info,add)in enumerate(rows):
            if idx<next_expected:continue
            k=pairs[sec['link'],info>>8]['name']
            if k not in BANKS:continue
            a,b,_=BANKS[k]
            if info&255==2:
                # The download category table is one ten-element C array of
                # data pointers. Check each word and the exact original order.
                require(k=='native_app_rom_launcher_files' and src['name']==table_section and (not split or src['flags']==50),'category reader')
                off=at-src['address']
                require(src['type']==1 and src['flags']&3==2 and 0<=off<=src['size']-4 and at%4==0,'category range')
                require(struct.unpack_from('<I',elf.data,src['offset']+off)[0]==a+add,'encoded category label')
                table.append((at,add))
                continue
            require(info&255==3 and rows[idx+1:idx+3]==[(at+2,info+1,add),(at+4,info+2,add)],'relocation triple '+k)
            next_expected=idx+3
            off=at-src['address']
            require(src['type']==1 and src['flags']&6==6 and 0<=off<=src['size']-6,'code range '+k)
            require(0<=add<b-a,'object offset '+k)
            x,y,z=struct.unpack_from('<3H',elf.data,src['offset']+off)
            require(x&0xe000==y&0xe000==0xc000 and z&0xfc00==0x6c00,'EXT EXT load '+k)
            value=((x&8191)<<19)|((y&8191)<<6)|((z>>4)&63)
            require(value==a+add,'encoded address '+k)
            uses[k].append(add)
    for k,vals in uses.items():
        require(len(vals)==BANKS[k][2],'references '+k)
        vals.sort()
    require(len(table)==10,'category label count')
    first=table[0][0]
    require(table==[(first+4*i,d)for i,d in enumerate((20,28,36,44,76,84,92,124,132,148))],'category array')
    return uses
def verify(full,probe):
    whole=audit(ELF32(full.read_bytes()),False)
    partial=audit(ELF32(probe.read_bytes()),True)
    require(whole==partial,'full/probe offsets differ')
    return dict(result='PASS',objects=len(whole),category_data_pointers=10,absolute_triples=sum(len(v) for v in whole.values()),
                bytes_already_counted=sum(b-a for a,b,n in BANKS.values()),offsets=whole)
