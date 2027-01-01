"""Exact SDK-rooted dictionary table, its ROM mirror and unrelated GBK words.

The SDK fixes the pointer in the general table. RT_Dict.h contains placeholders,
so callable signatures below are pinned recovered definitions, checked by the
same Clang AST contract audit as the other ROM CALL slots. No business type or
consumer is inferred from a dummy declaration, or a single matching literal.
"""
import hashlib,json,struct
from pathlib import Path

SOURCE='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
PRIMARY=0x2000b60
MIRROR=0x220ff7c
TABLES=(PRIMARY,MIRROR)
COUNT=28
EXTENT=156
CATALOG=Path(__file__).resolve().parents[1]/'profiles/dictionary-api-9288s.json'
DIGEST='9559e9c33e5185c79de8e647b6d988d70e05da17a94f90ebc62c3930942efe64'
GLYPHS=(0x20dc668,0x20dcae8,0x217c90c,0x21879e4)

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def require(value,why):
    if not value:raise ValueError('dictionary API: '+why)

def catalog():
    raw=CATALOG.read_bytes()
    require(digest(raw)==DIGEST,'catalog digest')
    data=json.loads(raw)
    require(data['schema']==1 and data['source_sha256']==SOURCE,'source/schema')
    require((data['primary'],data['mirror'],data['nonzero'],data['zero_suffix'],data['table_bytes'])==
            (hex(PRIMARY),hex(MIRROR),COUNT,11,EXTENT),'locations and sizes')
    items=data['entries']
    require([item['index'] for item in items]==list(range(COUNT)),'indices')
    require(len({r['provider'] for r in items})==len({r['original_target'] for r in items})==COUNT,'provider identity')
    return data

def selectors(data):
    return [dict(address=hex(table+4*r['index']),index=r['index'],table=hex(table),
                 provider=r['provider'],original_target=r['original_target'],
                 kind='Dictionary_general_API' if table==PRIMARY else 'Dictionary_API_mirror')
            for table in TABLES for r in data['entries']]

def validated_dictionary_API_slots(body,base,spec):
    data=catalog()
    require(base==0x2000000 and spec.get('source_sha256')==SOURCE and digest(body)==data['body_sha256'],'factory identity')
    require(digest(body[0x200:0x21c])==data['root_words_sha256'] and
            struct.unpack_from('<II',body,0x214)==(PRIMARY,0),'SDK GeneralTable.Dict address or sentinel')
    rows=selectors(data)
    require(rows==spec.get('ROM_dictionary_API_slots'),'all 56 exact selections required')
    template=body[PRIMARY-base:PRIMARY-base+EXTENT]
    require(digest(template)==data['table_sha256'] and not any(template[COUNT*4:]),'table/suffix bytes')
    require(body.find(template)==PRIMARY-base and body.find(template,PRIMARY-base+1)==MIRROR-base and
            body.find(template,MIRROR-base+1)<0,'unique table pair')
    providers={f['name']:f for f in spec['functions']}
    by_start={int(f['start'],16):f for f in spec['functions']}
    require(len(providers)==len(by_start)==len(spec['functions']),'duplicate provider or origin')
    result={}
    for row in rows:
        index=row['index'];name=row['provider'];at=int(row['address'],16)
        item=data['entries'][index]
        begin=int(item['original_target'],16);end=int(item['provider_end'],16)
        f=providers.get(name)
        require(f is not None and f==by_start.get(begin) and f['end']==item['provider_end'] and
                f['source']==item['source'] and not f.get('noreturn'),'ordinary provider mismatch '+name)
        require(digest(body[begin-base:end-base])==item['provider_bytes_sha256'] and
                struct.unpack_from('<I',body,at-base)[0]==begin,'provider extent or target '+name)
        for key in ('cpu_boundary','implicit_register_input_contract'):
            require(f.get(key)==item.get(key),'entry ABI '+name)
        proof=dict(SDK_root='T_GeneralRelocationTable.Dict_RelocationAddress',root_word='0x2000214',
                   SDK_table_root_offsets_compiled=True,SDK_business_prototypes_available=False,
                   role=row['kind'],record=row['table'],index=index,
                   canonical_table=hex(PRIMARY),mirror=hex(MIRROR),table_sha256=data['table_sha256'],
                   distinct_mirror_consumer_proven=False,
                   implicit_register_input_contract=item.get('implicit_register_input_contract',{}))
        result[at]=dict(original_target=item['original_target'],provider=name,table_kind=row['kind'],
                        evidence='profiles/dictionary-api-9288s.json',catalog_sha256=DIGEST,
                        C_signature=item['C_signature'],native_consumer_proof=proof)
    return result

def verify_dictionary_API_link(body,base,rebuilt,found):
    data=catalog()
    require(base==0x2000000 and digest(body)==data['body_sha256'],'unexpected original for link check')
    require(rebuilt[0x200:0x21c]==body[0x200:0x21c],'root table changed')
    expected=bytearray()
    for item in data['entries']:
        target=found[item['provider']]
        require(target and target!=int(item['original_target'],16),'old provider or zero after relocation')
        expected.extend(struct.pack('<I',target))
    expected.extend(bytes(EXTENT-len(expected)))
    for table in TABLES:
        require(rebuilt[table-base:table-base+EXTENT]==expected,'actual symbol order or reserved suffix '+hex(table))
    glyphs=data['glyph_proofs']
    require(tuple(int(a,16) for a in glyphs)==GLYPHS,'font resource offsets')
    for at in GLYPHS:
        row=glyphs[hex(at)]
        lead,trail=bytes.fromhex(row['GBK_hex'])
        index=(lead-0x81)*190+trail-(0x41 if trail>=0x80 else 0x40)
        glyph=0x20d40d0+index*32
        require(index==row['glyph_index'] and glyph==int(row['glyph_address'],16) and
                0<=row['byte_offset']<=28 and at==glyph+row['byte_offset'],'GBK glyph address')
        require(digest(rebuilt[glyph-base:glyph-base+32])==row['glyph_sha256'] and
                rebuilt[glyph-base:glyph-base+32]==body[glyph-base:glyph-base+32],'GBK resource changed '+hex(at))
    return dict(table_positions=list(map(hex,TABLES)),nonzero_slots_per_table=COUNT,zero_words_per_table=11,
                linked_table_sha256=digest(expected),preserved_GBK16_literals=glyphs)


def partition_font_matches(matches,proof,rebuilt,base,slots):
    """Separate exact, catalogued GBK pixels from open relocation questions.

    A matching 32-bit number alone is insufficient. The two independent font
    consumers must also see the original 32-byte glyph in the linked image.
    Reject a forged slot anywhere in these four glyphs, including unaligned
    slots crossing the boundaries.
    """
    records=catalog()['glyph_proofs']
    require(base==0x2000000 and records==proof['preserved_GBK16_literals'],'font identity')
    require(tuple(int(a,16) for a in records)==GLYPHS,'font inventory')
    pixels=[]
    pending=[]
    seen=set()
    for item in matches:
        at=int(item['address'],16)
        require(at not in seen,'duplicate literal')
        seen.add(at)
        if at not in GLYPHS:
            pending.append(item)
            continue
        row=records[hex(at)]
        lead,trail=bytes.fromhex(row['GBK_hex'])
        require(0x81<=lead<=0xfe and 0x40<=trail<=0xfe and trail!=0x7f,'invalid GBK sequence')
        index=(lead-0x81)*190+trail-(0x41 if trail>=0x80 else 0x40)
        start=0x20d40d0+index*32
        require(index==row['glyph_index'] and start==int(row['glyph_address'],16),'glyph identity')
        off=at-start
        require(off==row['byte_offset'] and 0<=off<=28 and not off%4,'word offset')
        require(all(p+4<=start or p>=start+32 for p in slots),'callback overlaps bitmap')
        buf=rebuilt[start-base:start-base+32]
        require(len(buf)==32 and digest(buf)==row['glyph_sha256'],'glyph pixels')
        require(item['action']=='left_unchanged' and
                hex(struct.unpack_from('<I',buf,off)[0])==row['word']==item['original_word'],'pixel value')
        pixels.append(dict(**item,owner='native_gui_rom_gbk_font',index=index,
                           gbk=row['GBK_hex'],byte_offset=off,bitmap_sha256=row['glyph_sha256']))
    return pixels,pending
