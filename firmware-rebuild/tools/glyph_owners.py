"""Verify full-link glyph ROM references and the same C objects in the probe."""
import struct
from fixed_c_data_symbols import ELF32

# start, end, S1C33 absolute references in the pinned toolchain
BANKS={
    'native_gui_rom_raw_fonts':(0x209b234,0x20ccf7c,4),
    'native_gui_rom_gbk_font':(0x20d40d0,0x218f150,2),
}
EXPECTED={
    'native_gui_rom_raw_fonts':[0x5378,0xa2c8],
    'native_gui_rom_gbk_font':[0],
}
def require(condition,reason):
    if not condition:raise ValueError('glyph records: '+reason)
def names(spec):
    for k in BANKS:
        require(k not in spec['bindings'] and k not in spec.get('imports',{}),'unexpected external table '+k)
    for old in ('native_gui_text_ROM12_symbols','native_gui_text_ROM12_letters','native_gui_text_ROM16_GBK'):
        require(old not in spec['bindings'] and old not in spec.get('imports',{}),'stale font alias '+old)
    return set(BANKS)
def audit(elf,probe):
    require(elf.etype==2 and elf.flags==0,'probe ELF' if probe else 'full ELF')
    pairs={(s['table'],s['index']):s for s in elf.symbols}
    uses={key:[] for key in BANKS}
    refs={'.c_body_native_input_GetGlyph':{k:[] for k in BANKS},
          '.c_native_gui_text_RawBitmap':{k:[] for k in BANKS}}
    for k,(a,b,_)in BANKS.items():
        defs=[s for s in elf.symbols if s['name']==k]
        require(len(defs)==1,'symbol '+k)
        sym=defs[0]
        section='.'+k.removeprefix('native_')
        require(sym['bind']==1 and sym['value']==a and not sym['other'],'symbol value '+k)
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
            require(info&255==3 and rows[idx+1:idx+3]==[(at+2,info+1,add),(at+4,info+2,add)],'relocation triple '+k)
            next_expected=idx+3
            off=at-src['address']
            require(src['type']==1 and src['flags']&6==6 and 0<=off<=src['size']-6,'code range '+k)
            require(0<=add<b-a,'object offset '+k)
            x,y,z=struct.unpack_from('<3H',elf.data,src['offset']+off)
            require(x&0xe000==y&0xe000==0xc000 and z&0xfc00==0x6c00,'EXT EXT load '+k)
            value=((x&8191)<<19)|((y&8191)<<6)|((z>>4)&63)
            require(value==a+add,'encoded address '+k)
            require(src['name']in refs,'unexpected glyph consumer '+src['name'])
            refs[src['name']][k].append(add)
            uses[k].append(add)
    for name,observed in refs.items():
        require({k:sorted(vals) for k,vals in observed.items()}==EXPECTED,'12/16 dot owner offsets '+name)
    for k,vals in uses.items():
        require(len(vals)==BANKS[k][2],'references '+k)
        vals.sort()
    return uses
def verify(full,probe):
    whole=audit(ELF32(full.read_bytes()),False)
    partial=audit(ELF32(probe.read_bytes()),True)
    require(whole==partial,'full/probe offsets differ')
    return dict(result='PASS',objects=len(whole),absolute_triples=sum(len(v) for v in whole.values()),
                bytes_already_counted=sum(b-a for a,b,n in BANKS.values()),offsets=whole)
