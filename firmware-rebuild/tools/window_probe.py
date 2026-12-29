# SPDX-License-Identifier: Apache-2.0
"""Extract the same typed ROM fields for the isolated and full C links.

Each span is disjoint. Retain separate fragments to avoid replacing
intervening factory data in an isolated test of the C module.
"""
import re,struct,subprocess
from fixed_c_data_symbols import ELF32,require
import gui_rom_data as rom

WINDOWS=(
    ('drawing',0x209a000,940,'e8cbd5530df24360ad6d107dd77db6989463f3a25e0786093e5a554527185666'),
    ('control_images',0x209a6e8,2436,'74bfc13e509d8b0a00a01ce42a0035fd0c164e1d5d7a2c5108a9977a07e00f03'),
    ('system_names',0x209b19c,152,'e9232c6ba8dcbd5673ed8627cbff4fa6d5383c4dd59bee8b5f49c82d7e12d67a'),
    ('dialog_labels',0x20cd204,396,'f8beb049ec2353b2a9d7130d727ed7c59752954a1ec3894abd79c24182acf4d2'),
    ('startup_text',0x20cf3b4,700,'d110c9215a9e2b038319cf7b035eb44fa519c4c8d976a59eba4f7280e01eda5c'),
    ('gif_control',0x20d4078,88,'95a873966c30c763570cf46c9c0a7e42d324660bfd39f9fc7102c5f82a9420fe'),
)
# Two raw font banks are read directly by both the text and touch engines.
# Neither their intervals nor the IME records include legacy dispatch tables.
FONT_IME=(
    ('raw_fonts',0x209b234,204104,'84e962147fae147ff9a0b8321f28c450c599564d4182aaca6985cb0629e49e4a'),
    ('gbk_font',0x20d40d0,766080,'f6dc9086e22981d230e67ada07350f2b5c98f2c6adf77c0ede8102231ad50619'),
    ('ime_images',0x218f150,32036,'8dc9b5a9ce317d62298c2e6810f3c1380713ae945e284fb5f718bdf04a566d07'),
    ('ime_characters',0x2196e74,222976,'6df7b19899159060f5ad4c9eeb7192c4d00854bbe2bb507f016939b3ca5c9f94'),
    ('ime_keys',0x21cd574,432,'a39e0ba6d0f31b60b37bb3001cdc585fea34bdc963be4059ca301ce307903d20'),
    ('ime_title',0x21cd7a8,4,'7a43151e9dabd746802533f91ee7d5d9531a2788bff62525c4d64a8706d4649c'),
)
TABLES=tuple(sorted(WINDOWS+FONT_IME,key=lambda row:row[1]))
TYPES={'raw_fonts':'GuiRawFonts','gbk_font':'GuiGbkFont',
       'ime_characters':'GuiImeCharacterTables','ime_keys':'GuiImeKeys'}
FIELDS={
    'native_gui_button_state_bitmap':('control_images',416),
    'native_gui_main_class_name':('system_names',72),
    'native_gui_empty_caption':('system_names',84),
    'native_gui_locale_gb2312':('dialog_labels',388),
    'native_gui_caption_zero_length':('startup_text',24),
    'native_gui_packed_tail_masks':('gif_control',0),
}
def sec(k):return '.gui_rom_'+k
def name(k):return 'native_gui_rom_'+k
BASE={k:a for k,a,_,_ in TABLES}
NAMES={name(k):a for k,a in BASE.items()}
EXTERNAL={old:hex(BASE[k]+offset) for old,(k,offset) in FIELDS.items()}
WINDOW_NAMES={name(k)for k,*_ in WINDOWS}
FONT_ALIASES={name(k):hex(a) for k,a,*_ in FONT_IME}
RASTER={'native_gui_color_palette':hex(BASE['drawing']+752),
        'native_gui_row_keep_low':hex(BASE['gif_control']+12),
        'native_gui_row_keep_high':hex(BASE['gif_control']+24)}
OLD_FIELDS=EXTERNAL|RASTER
REMOVE=['--remove-section='+sec(k) for k in BASE]

def enabled(spec):
    owners={'button_frames.c','desktop_support.c','gui_window_classes.c','gui_control.c',
            'gui_caption_pool.c','gui_fb2_remaining.c','gui_packed_stream.c',
            'gui_gal_color.c','gui_gc_lifecycle.c','gui_gc_palette.c','gui_packed_rows.c'}
    if not any(f['source'] in owners for f in spec['functions']):
        return False
    from nls_probe import legacy_gui_snapshot
    bindings=set(spec['bindings'])|set(spec.get('imports',{}))
    require(not NAMES.keys() & bindings,'external window data owner')
    require(legacy_gui_snapshot(spec) or not OLD_FIELDS.keys() & bindings,'external window field')
    return True

def retired(previous,current):
    require(enabled(current),'missing window consumers')
    require(not OLD_FIELDS.keys() & set(current['bindings']),'retained old window fields')
    require(not (OLD_FIELDS.keys()|NAMES.keys()) & set(previous.get('imports',{})),'old window import')
    old=previous['bindings']
    found={k:old[k] for k in (OLD_FIELDS.keys()|NAMES.keys()) & old.keys()}
    prior_fields={k:v for k,v in found.items() if k in EXTERNAL}
    prior_fonts={k:v for k,v in found.items() if k in FONT_ALIASES}
    prior_raster={k:v for k,v in found.items() if k in RASTER}
    require(not prior_raster or prior_raster==RASTER,'partial or redirected raster field')
    require(len(found)==len(prior_fields)+len(prior_fonts)+len(prior_raster),'external owner')
    require(not prior_fields or prior_fields==EXTERNAL,'partial or redirected window field')
    require(not prior_fonts or prior_fonts==FONT_ALIASES,'partial or redirected font bank')
    return found

def layout():
    return ''.join(f' {sec(k)} {at:#x} : {{ KEEP(*({sec(k)})) }}\n'
                   f' ASSERT(SIZEOF({sec(k)}) == {size} && {name(k)} == {at:#x}, '
                   f'"invalid window resource {k}")\n' for k,at,size,_ in TABLES)

def object_path(out):
    return out/'window'/'native_window_fields.o'

def compile_object(source,src,out,clang):
    raw=source.read_bytes()
    require(rom.sha(raw)==rom.SOURCE,'window resource input')
    body=raw[64:]
    rom.check_source(body)
    lines=['#include "native_gui_rom_views.h"','#include "native_ime_resources.h"']
    for k,a,z,digest in TABLES:
        require((a,a+z,sec(k)) in rom.REGIONS,'window region '+k)
        data=body[a-rom.BASE:a-rom.BASE+z]
        require(rom.sha(data)==digest,'window input extent '+k)
        r=rom.Reader(data)
        extra,kind,initializer=rom.components(k,r,a)
        require(kind==TYPES.get(k,'GuiBank_'+k) and r.pos==z,'window schema '+k)
        if k in TYPES:
            require(not extra,'additional font schema '+k)
        else:
            lines.append(extra[extra.index('_Static_assert('):])
        lines.append(f'__attribute__((used,aligned(4),section("{sec(k)}"))) '
                     f'const struct {kind} {name(k)}={initializer};')
        lines.append(f'_Static_assert(sizeof({name(k)})=={z},"{k} extent");')
    obj=object_path(out)
    obj.parent.mkdir(exist_ok=True)
    subprocess.run([clang,'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin',
                    '-fno-stack-protector','-Wall','-Wextra','-Werror',
                    '-Wno-unterminated-string-initialization','-I',src,
                    '-x','c','-','-c','-o',obj],input=('\n'.join(lines)+'\n').encode('ascii'),check=True)
    extract(obj,linked=False)
    return obj

def extract(path,*,linked):
    elf=ELF32(path.read_bytes())
    require(elf.etype==(2 if linked else 1) and elf.flags==0,'window ELF type')
    owned=set()
    chunks={}
    for k,a,z,digest in TABLES:
        symbols=[s for s in elf.symbols if s['name']==name(k)]
        sections=[s for s in elf.sections if s['name']==sec(k)]
        require(len(symbols)==len(sections)==1,'window object multiplicity '+k)
        sym,s=symbols[0],sections[0]
        pos=a if linked else 0
        require((sym['value'],sym['size'],sym['type'],sym['bind'],sym['other'],sym['shndx'])==
                (pos,z,1,1,0,s['index']),'window object definition '+k)
        require((s['type'],s['flags'],s['align'],s['size'],s['address'])==
                (1,2,4,z,pos),'read-only window section '+k)
        data=elf.payload(s)
        require(rom.sha(data)==digest,'window resource payload '+k)
        owned.add(s['index'])
        chunks[k]=data
    for s in elf.sections:
        if not linked and s['flags']&2 and s['size']:
            require(s['index'] in owned,'unexpected window section')
        if s['type'] not in (4,9):continue
        width=12 if s['type']==4 else 8
        require(linked and s['info'] not in owned and s['size']%width==0,'window relocation')
        payload=elf.payload(s)
        for i in range(0,len(payload),width):
            address,=struct.unpack_from('<I',payload,i)
            require(not any(a<=address<a+z for _,a,z,_ in TABLES),'relocation into window data')
    require(chunks['drawing'][800:804]==bytes(4),'palette padding')
    masks=chunks['gif_control']
    require(masks[12:20]==bytes(255>>i for i in range(8)) and
            masks[24:32]==bytes(255^(255>>i) for i in range(8)),'packed row masks')
    require(not chunks['startup_text'][24] and not chunks['system_names'][84],'caption sentinels')
    require(chunks['dialog_labels'][388:]==b'GB2312\x00\x00','locale label')
    return chunks

def contract():
    return {k:dict(file='C-window-'+k+'.bin',address=hex(a),bytes=z,sha256=h)
            for k,a,z,h in TABLES}

def split(elf):
    data=extract(elf,linked=True)
    for k,m in contract().items():
        elf.with_name(m['file']).write_bytes(data[k])
    return contract()

def compare(elf,metadata):
    require(metadata==contract(),'window metadata')
    chunks=extract(elf,linked=True)
    require(chunks==extract(object_path(elf.parent),linked=False),'window object mismatch')
    for k,m in metadata.items():
        require(elf.with_name(m['file']).read_bytes()==chunks[k],'window fragment '+k)
    return chunks

def portable_layout(text):
    # Historical layouts have the three raster fields and optionally six window fields.
    # Remove them only as an exact, complete set. Keep unrelated symbols.
    pattern=r'(?m)^\s*('+'|'.join(map(re.escape,OLD_FIELDS.keys()|NAMES.keys()))+r')\s*='
    present=re.findall(pattern,text)
    if not present:return text
    expected=RASTER if set(present)==set(RASTER) else OLD_FIELDS
    require(len(present)==len(expected) and set(present)==set(expected),'portable window aliases')
    for alias,addr in expected.items():
        line=alias+' = '+addr+';\n'
        require(text.count('\n'+line)==1,'portable window assignment '+alias)
        text=text.replace('\n'+line,'\n')
    return text

CALLERS={
    ('glyph',8):'native_gui_button_state_bitmap',
    ('native_gui_desk_InitBackground',20):'native_gui_locale_gb2312',
    ('native_gui_caption_alloc',110):'native_gui_caption_zero_length',
    ('native_gui_CreateWindowEx',220):'native_gui_empty_caption',
    ('native_gui_packed2_ReadPackedRow',150):'native_gui_packed_tail_masks',
    ('native_gui_packed2_GetStream',216):'native_gui_packed_tail_masks',
    ('native_gui_GetClassName',0):'native_gui_main_class_name',
}

# Tuple values give the typed C object, the relocation addend and any
# folded field displacements. Clang materializes the control bank once
# per path and addresses both row masks from that same register.
RASTER_CALLS={
    ('native_gui_gal_InitOutput',84):('drawing',752,()),
    ('native_gui_gal_SetColorfulPalette',182):('drawing',754,()),
    ('native_gui_gal_UnmapPixel',70):('drawing',0,((82,752,0x24ba),(88,753,0x24ba),(96,754,0x24ba))),
    ('native_gui_packed2_CopyRow',398):('gif_control',0,((418,12,0x24ed),(440,24,0x244e))),
    ('native_gui_packed2_CopyRow',958):('gif_control',0,((988,24,0x24db),(1014,12,0x24cc))),
}

def readers(path):
    """Check the wide-immediate C33 encodings and the ELF addends separately."""
    elf=ELF32(path.read_bytes())
    symbols=elf.symbols
    require(not any(s['name'] in OLD_FIELDS for s in symbols),'retained window alias')
    expected={key:(*FIELDS[old],()) for key,old in CALLERS.items()}
    expected.update(RASTER_CALLS)
    sites=[]
    for tab in elf.sections:
        if tab['type']!=4:continue
        rows=[(at,info&255,symbols[info>>8]['name'],a)
              for at,info,a in struct.iter_unpack('<IIi',elf.payload(tab)) if symbols[info>>8]['name'] in WINDOW_NAMES]
        if not rows:continue
        sec=elf.sections[tab['info']]
        require(len(rows)%3==0 and sec['flags']&4,'window reference section')
        for i in range(0,len(rows),3):
            pc,_,owner,add=rows[i]
            require(rows[i:i+3]==[(pc+2*j,3+j,owner,add) for j in range(3)],'window relocation encoding')
            functions=[s for s in symbols if s['type']==2 and s['shndx']==sec['index']
                       and s['value']<=pc<pc+6<=s['value']+s['size']]
            require(len(functions)==1,'window consumer')
            fn=functions[0]
            key=(fn['name'],pc-fn['value'])
            require(key in expected,'unexpected window reference '+str(key))
            table,offset,fields=expected.pop(key)
            require((owner,add)==(name(table),offset),'window field relocation')
            a,b,c=struct.unpack_from('<3H',elf.payload(sec),pc-sec['address'])
            require(a>>13==b>>13==6 and c&0xfc00==0x6c00,'window load immediate')
            target=((a&8191)<<19)|((b&8191)<<6)|((c>>4)&63)
            require(target==NAMES[owner]+add,'window field address')
            if key in CALLERS:
                require(target==int(EXTERNAL[CALLERS[key]],16),'window field byte')
            folded=[]
            for off,delta,opcode in fields:
                require(0<=off<=fn['size']-4,'raster read extent')
                where=fn['value']+off-sec['address']
                words=struct.unpack_from('<2H',elf.payload(sec),where)
                require(words==(0xc000|delta,opcode),'raster unsigned byte read')
                folded.append(dict(load_offset=off+2,displacement=delta,field=hex(target+delta)))
            row=dict(function=key[0],offset=key[1],owner=owner,addend=add,address=hex(target))
            if folded:row['folded']=folded
            sites.append(row)
    require(not expected,'missing window reference')
    return sorted(sites,key=lambda v:(v['function'],v['offset']))

def verify(full,probe,metadata):
    require(extract(full,linked=True)==compare(probe,metadata),'window linkage')
    sites=readers(full)
    require(sites==readers(probe),'inconsistent window callers')
    return dict(records=metadata,readers=sites)

