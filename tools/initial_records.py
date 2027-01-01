"""Factory runtime copy. Typed values are separate from code relocations."""
from pathlib import Path
import hashlib,struct,subprocess
BASE,FIRST,RAM=0x2000000,0x225270c,0x2380000
STOP,END=0x118f8,0x15978
PIN='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
SOURCE='boot_initial_records.c'
DIGEST='aacb3f4e466abc28c9aacad86190ce8f965e52a075c05f5a725a6b28dc73709b'
SHELL_LAYOUT_HASH='5057844445ef65433a42bc16a639cf57e7d7aeb55d5e53d8244cc879cdf8f8d0'
DICTIONARY_HISTORY_HASH='16b5b53eb1300c8db5e3dc3d144249dd8a5c84698f8da63053f7fb260f5ad2f2'
DICTIONARY_CACHE_HASH='9ebed70c9640358c3de91d98e9cebae8d37133f30ced41f6d6aa4a17c6929582'
LAUNCHER_INITIAL_HASH='7b691ac04f47e098b398dbc2d505bae573fbbd0010f51f7ee49b9966e872cc95'
LAUNCHER_TABLE_HASH='e318cece6b65cc7e5e5d5dc78ebe44909bb85418c6d9278b593c1ba1a8a858e2'
DICTIONARY_SEARCH_HASH='ca8eb9de2c0fb02e36f3b14380542dfe181c67dc51d8001195a64cdc2cf9713f'
DICTIONARY_PANEL_HASH='cb6839e342af9f439b542aa0a729fda74bac1cdab06820359d33911df879564c'
DICTIONARY_CATALOG_HASH='cfc40fea75bedc286f5e51b18e678a60c580cdb5472dbd7b8fe7a54e9650b43f'
DICTIONARY_NAV_HASH='c4c08ce17d160a1a6452d1de31a667313f72480c049e55c30cd3f08f497aa44d'
DICTIONARY_RECORD_HASH='3352d3c168ba16697903328bd358aba5e5dac0a0279894fafefa93b8a40c9893'
DICTIONARY_SOURCE_HASH='8a2f1ec4b071586d6a62e02fb30871eaeb66fc68b96a28a46ecb4d9dce9038ba'
DICTIONARY_VIEW_HASH='e1910ace6865aaaeb236f17d5595b879f004922fd2ae60886f6fff62469f93d8'
KEY_SCAN_HASH='558a24862030e5a1879a95f01359d44087fc418f761bdb621cad69f21d2927e6'
SCREEN_LAYOUT_HASH='2694bc2835476e37777075ba113784dc1e43a71bbcb659c1b75cc194f9d2160e'
IME_STATE_HASH='cdf0f77fe349b17d512e6b27bf7813ae47a0d8bfef9b4c0110e1daa81814598d'
INPUT_STATE_HASH='986885ab1dd43ef4df231c1d30c8739292c9409facf15d38291dafaf34b933bd'
PLAYER_ROM_HASH='6a39df3b0569859cb619c32eaab6869d122e7ae76e0b9471c016bf45bb62b330'
OPTIONS_HEADER_HASH='482f637cab3b7dcfca8f5eb6c4c102256ee192872645b2eb28cc8060fb072db0'
IO_HEADER='native_boot_io.h'
IO_HEADER_HASH='a318352c3df3ef9d9fb7f9ad56c23cdd26fcda7ddd5041f815efd5d0ff239a3b'
PLAYER_HEADER='native_mp3_boot.h'
PLAYER_HEADER_HASH='3d93054e2b9fbba59fea27d59e44390116f0bd6578e091b1a4b3c1d8172b9690'
RECORDS=(
    ('board',0,0x20),('input_slots',0x68,0x70),('pointer',0xa8,0xdc),('gal_slot',0xf8,0xfc),
    ('gc',0x19c,0x1e4),('gc_slots',0x1ec,0x1f4),('graphics',0x208,0x3a8),
    ('gb2312',0x3c4,0x3d8),('gbk',0x3f4,0x408),('charsets',0x424,0x43c),('fonts',0x468,0x5ac),
    ('vbf',0x5d8,0x664),('desktop',0x664,0x744),('launcher',0x744,0x8fc),
    ('source5',0x8fc,0x18f4),('popup',0x18f4,0x68f8),('dictionary',0x68f8,0x7ef4),
    ('source6',0x7ef4,0x8eec),('source8',0x8eec,0x9ee4),('source0',0x9ee4,0xaedc),
    ('history',0xaedc,0xaee4),('source2',0xaee4,0xbedc),('source7',0xbedc,0xced4),
    ('source4',0xced4,0xdecc),('source3',0xdecc,0xeec4),('files',0xeec4,0xf0dc),
    ('settings',0xf0dc,0xf170),('account',0xf170,0xf414),('player_windows',0xf414,0xf67c),
    ('player_skin',0xf67c,0xf888),('source1',0xf888,0x10880),('source9',0x10880,0x11878),
    ('storage',0x11878,STOP))
GAPS=[(x[2],y[1])for x,y in zip(RECORDS,RECORDS[1:])if x[2]!=y[1]]
def dictionary_lookup_prefix():
    # "Reverse lookup" in the original UI, with three visible spaces before
    # the two characters and the opening lenticular bracket. End with NULs.
    text=' \u53cd \u67e5 \u3010'.encode('gbk')
    require(len(text)==9,'dictionary prefix encoding')
    return text.ljust(12,b'\0')
TEXT_FIELDS=((0xf368,20),(0xf380,20),(0xf398,20),(0xf3b0,20),(0xf3d0,20))
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,reason):
    if not ok:raise ValueError('startup records: '+reason)
MEDIA_HEADER='native_private_media_storage.h'
MEDIA_HEADER_HASH='226b7b76ee3b0b54de54bccb5e587274a552959acd7fa8db0584e95666e526f8'
MEDIA_HASH='3ea6fed41666f796b9446ab30378789ee45ddc7676a0c9e964cdafec28d08e9c'
MEDIA_NAME='native_boot_private_media'
def media_initializer(raw,src):
    # No inferred contents, normalization, decoding or generated substitute.
    # Compile solely from the two exact records in the pinned local input.
    start=64+FIRST-BASE+STOP
    private=raw[start:start+END-STOP]
    require(len(private)==0x4080 and sha(private)==MEDIA_HASH,'local media input')
    require(sha((Path(src)/MEDIA_HEADER).read_bytes())==MEDIA_HEADER_HASH,'media record header')
    def bytes_field(b):return '{'+','.join(str(x) for x in b)+'}'
    return ('#include "'+MEDIA_HEADER+'"\n'
            '__attribute__((used,section(".boot_init.private_media"),aligned(4)))\n'
            'const struct native_media_startup_tables '+MEDIA_NAME+' = {\n'
            ' .position_bytes='+bytes_field(private[:0x4000])+',\n'
            ' .width_bytes='+bytes_field(private[0x4000:])+'\n};')
def media_record(payload,actual):
    require(len(payload)==len(actual)==END and END-STOP==0x4080,'media extent')
    require(actual[STOP:]==payload[STOP:] and sha(payload[STOP:])==MEDIA_HASH,'private record bytes')
    return dict(symbol=MEDIA_NAME,rom=hex(FIRST+STOP),ram=hex(RAM+STOP),size=END-STOP,
                sha256=MEDIA_HASH,header_sha256=MEDIA_HEADER_HASH,
                fields=[dict(name='position_bytes',rom=hex(FIRST+STOP),ram=hex(RAM+STOP),size=16384),
                        dict(name='width_bytes',rom=hex(FIRST+STOP+16384),ram=hex(RAM+STOP+16384),size=128)])
def compile_data(original,src,out,clang,extra=None):
    raw=Path(original).read_bytes()
    require(sha(raw)==PIN,'unknown factory input')
    root=Path(src)if extra is None else Path(extra)
    text=(root/SOURCE).read_text('ascii')
    require(sha(text.encode('ascii'))==DIGEST,'unexpected source')
    require(sha((Path(src)/'native_fs_usb_rom.h').read_text('ascii').encode())=='3db7461797a9fbceff7d09949e6786797cd5cf90f49bdcd1c83104cea2c950b3','boot USB descriptor layout')
    require(sha((Path(src)/'native_dictionary_backdrops.h').read_bytes())=='3a05136634e9392e35cfafb542ed894270253fa7d25beb0e6538698b453075fa','native_dictionary_backdrops.h catalog layout')
    require(sha((Path(src)/'native_dictionary_labels_rom.h').read_bytes())=='d8787ba50cec167f8f5994578c96b0c7a278ff92277135abd5e572bf47b4d2c5','native_dictionary_labels_rom.h catalog layout')
    require(sha((Path(src)/'native_file_panel_rom.h').read_bytes())=='02c07533dff62843a34ad87f59c001840cb82395768798f3b475e7f38821a6dc','native_file_panel_rom.h catalog layout')
    require(sha((Path(src)/'native_gui_locale.h').read_bytes())=='5224e40f41488b3c318374b525077cff0155ab459d94effa2c73a2f8fcd81946','native_gui_locale.h startup layout')
    require(sha((Path(src)/'native_font_file_slot.h').read_bytes())=='f6067df868532b398bf251199f05922f195e801dc2611a60ed13ad1618e0e49a','native_font_file_slot.h startup layout')
    require(sha((Path(src)/'native_shell_resources.h').read_text('ascii').encode())==SHELL_LAYOUT_HASH,'launcher shell layout')
    require(sha((Path(src)/'native_gui_font_rom.h').read_text('ascii').encode())=='e4e1cf820a1c7b481da2fc3c29afaf64a61d5df1635c463bb6cb7fd7c306d7f9','native_gui_font_rom.h startup layout')
    require(sha((Path(src)/'native_gui_rom_data.h').read_text('ascii').encode())=='4680d6ef560fce3421a7dc98a9817e38d978317457783b5a522f203cb201d116','native_gui_rom_data.h startup layout')
    require(sha((Path(src)/'native_gui_stock_images.h').read_text('ascii').encode())=='5f3a472f4846ae48bcbd8ef153ef5403221009d365e1aede75a235ea87aca771','native_gui_stock_images.h startup layout')
    require(sha((Path(src)/'native_dialog_records.h').read_text('ascii').encode())=='d9c51ca201d23deae78b7be1d193e0c9ab46fbb003cef589bc07dd7224e1c9ea','native_dialog_records.h layout')
    require(sha((Path(src)/'native_file_windows.h').read_text('ascii').encode())=='817e254dcf03ca1142d39074fee4188eb99dbd432a266e18ebf74c8a8b96c22f','native_file_windows.h layout')
    require(sha((Path(src)/'native_launcher_initial.h').read_text('ascii').encode())==LAUNCHER_INITIAL_HASH,'launcher startup layout')
    require(sha((Path(src)/'native_launcher_programs.h').read_text('ascii').encode())==LAUNCHER_TABLE_HASH,'launcher program table layout')
    require(sha((Path(src)/'native_registry.h').read_text('ascii').encode())=='c7c2d85e82299aa3d3299d2711f66382a984e8dc156292960d9bf4f7f41ccd22','native_registry.h startup layout')
    require(sha((Path(src)/'native_builtin_images.h').read_text('ascii').encode())=='9a498a5ecb0c75a9a06bb0ff13d1fce923b3c10f26305a37b4ea3aca980ff602','native_builtin_images.h startup layout')
    require(sha((Path(src)/'native_launcher_row_layout.h').read_text('ascii').encode())=='177702f16b6e63db472a06ed32688578d66f24148e02df995d182fdbc30316e1','native_launcher_row_layout.h startup layout')
    require(sha((Path(src)/IO_HEADER).read_text('ascii').encode('ascii'))==IO_HEADER_HASH,'unexpected I/O header')
    require(sha((Path(src)/'native_screen_layout.h').read_text('ascii').encode())==SCREEN_LAYOUT_HASH,'desktop initialization layout')
    require(sha((Path(src)/'native_ime_state_ram.h').read_text('ascii').encode())==IME_STATE_HASH,'IME startup layout')
    require(sha((Path(src)/'native_input_state.h').read_text('ascii').encode())==INPUT_STATE_HASH,'input state layout')
    require(sha((Path(src)/'native_dictionary_view_ram.h').read_text('ascii').encode())==DICTIONARY_VIEW_HASH,'dictionary viewer layout')
    require(sha((Path(src)/'native_dictionary_catalog_ram.h').read_text('ascii').encode())==DICTIONARY_CATALOG_HASH,'dictionary catalog layout')
    require(sha((Path(src)/'native_dictionary_history_ram.h').read_text('ascii').encode())==DICTIONARY_HISTORY_HASH,'dictionary history layout')
    require(sha((Path(src)/'native_dictionary_cache_ram.h').read_text('ascii').encode())==DICTIONARY_CACHE_HASH,'dictionary source cache layout')
    require(sha((Path(src)/'native_dictionary_search_ram.h').read_text('ascii').encode())==DICTIONARY_SEARCH_HASH,'dictionary search layout')
    require(sha((Path(src)/'native_dictionary_panel_ram.h').read_text('ascii').encode())==DICTIONARY_PANEL_HASH,'dictionary panel layout')
    require(sha((Path(src)/'native_download_display.h').read_text('ascii').encode())=='bbf09675396a4b8dd9358529a1787d995126ef26d0170bcd05ea9819dcd5bb28','download list startup display')
    require(sha((Path(src)/'native_dictionary_navigation_ram.h').read_text('ascii').encode())==DICTIONARY_NAV_HASH,'dictionary navigation layout')
    require(sha((Path(src)/'native_dictionary_record.h').read_text('ascii').encode())==DICTIONARY_RECORD_HASH,'dictionary record layout')
    require(sha((Path(src)/'native_dictionary_source_ram.h').read_text('ascii').encode())==DICTIONARY_SOURCE_HASH,'dictionary source layout')
    require(sha((Path(src)/'native_key_scan_ram.h').read_text('ascii').encode())==KEY_SCAN_HASH,'input activity layout')
    require(sha((Path(src)/'native_options_ram.h').read_bytes())==OPTIONS_HEADER_HASH,'unexpected settings layout')
    require(sha((Path(src)/'native_option_images.h').read_bytes())=='18ad71a8a917697a1e52798e27573000c6400ac060262b8a2d9e59bb8086f012','option image addresses')
    require(sha((Path(src)/'native_preferences_rom.h').read_bytes())=='0ee5011b3e9094ed3eb57eddcaced5d3e190e0e598400cc6562e67de338fd17c','settings ROM addresses')
    require(sha((Path(src)/PLAYER_HEADER).read_text('ascii').encode('ascii'))==PLAYER_HEADER_HASH,'unexpected player header')
    require(sha((Path(src)/'native_mp3_rom.h').read_text('ascii').encode())==PLAYER_ROM_HASH,'player template offsets changed')
    lines=[]
    prefix=dictionary_lookup_prefix()
    lines.append('#define BOOT_TEXT_0 {'+','.join(hex(x)for x in prefix)+'}')
    # Keep the other five bounded labels local, with original BOOT_TEXT indices.
    for i,(off,n)in enumerate(TEXT_FIELDS,1):
        a=64+FIRST-BASE+off
        label=raw[a:a+n]
        require(len(label)==n and label[-1]==0,'invalid label')
        lines.append('#define BOOT_TEXT_'+str(i)+' {'+','.join(hex(x)for x in label)+'}')
    lines.append(text)
    lines.append(media_initializer(raw,src))
    obj=Path(out)/'boot_initial_records.o'
    p=subprocess.run([str(clang),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin',
        '-fno-stack-protector','-Wall','-Wextra','-Werror','-I',str(src),'-x','c','-','-c','-o',str(obj)],
        input='\n'.join(lines).encode('ascii'),stderr=subprocess.PIPE)
    if p.returncode:
        raise ValueError('boot records compiler: '+'\n'.join(x for x in p.stderr.decode(errors='replace').splitlines()if 'error:'in x))
    return obj
def slots(spec):
    result={}
    funcs={r['name']:int(r['start'],0)for r in spec['functions']}
    for group,rows in spec.items():
        if not(group.startswith('ROM_')and group.endswith('_slots')):continue
        for r in rows:
            a=int(r['address'],0)-FIRST
            if not 0<=a<END:continue
            sym=r['provider']
            require(a not in result and int(r['initialized_RAM_address'],0)==RAM+a,'callback RAM address')
            require(funcs[sym]==int(r['original_target'],0),'callback provider')
            result[a]=(sym,funcs[sym])
    require(len(result)==129 and set(result)=={j for a,z in GAPS for j in range(a,z,4)},'callback coverage')
    return result
def incbin(a,z):return f'.incbin "original-body.bin", {FIRST-BASE+a}, {z-a}'
def cut(text,spec):
    marker='.section .native_after_runtime,"a",@progbits\n'
    require(text.count(marker)==1,'requires runtime table split')
    left,last=text.split(marker)
    before=[]
    pos=0;providers=slots(spec)
    for a,z in GAPS:
        before.append(incbin(pos,a))
        for offset in range(a,z,4):
            row='.long '+providers[offset][0]
            before.append(row)
        pos=z
    before.append(incbin(pos,END))
    require(last.splitlines()==before,'unexpected existing payload layout')
    return left+marker
def layout(t):
    old=' .native_after_runtime : { *(.native_after_runtime) }'
    require(t.count(old)==1 and '.boot_init.' not in t,'runtime layout')
    lines=[f' ASSERT(. == {FIRST:#x}, "initial records begin")',
           ' .native_after_runtime : {','    *(.native_after_runtime)']
    tables={a:k for (a,z),k in zip(GAPS,CALLS)}
    pos=0
    for n,a,z in RECORDS:
        if a!=pos:lines.append(f'    KEEP(*(.boot_calls.{tables[pos]}))')
        lines.append(f'    KEEP(*(.boot_init.{n}))')
        pos=z
    lines+=['    KEEP(*(.boot_init.private_media))',' }',f' ASSERT(. == {FIRST+END:#x}, "initial records end")']
    return t.replace(old,'\n'.join(lines))
def verify(elf,source,rebuilt,spec):
    """Check full ROM-to-RAM placement, static fields and all movable slots."""
    payload=source[FIRST-BASE:FIRST-BASE+END]
    actual=rebuilt[FIRST-BASE:FIRST-BASE+END]
    require(len(payload)==len(actual)==END,'template extent')
    providers=slots(spec)
    raw=Path(elf).read_bytes()
    require(raw[:6]==b'\x7fELF\x01\x01','ELF32')
    ph,sh=struct.unpack_from('<II',raw,28)
    ps,pn,ss,sn,st=struct.unpack_from('<5H',raw,42)
    require(ps==32 and ss==40 and st<sn,'ELF tables')
    secs=[struct.unpack_from('<10I',raw,sh+i*ss)for i in range(sn)]
    segs=[struct.unpack_from('<8I',raw,ph+i*ps)for i in range(pn)]
    def string(idx,offset):
        p=secs[idx][4]+offset
        return raw[p:raw.index(0,p,secs[idx][4]+secs[idx][5])].decode()
    names=[string(st,r[0])for r in secs]
    sec='.native_after_runtime'
    require(names.count(sec)==1,'missing template')
    idx=names.index(sec);s=secs[idx];pos=s[4]
    require(s[1:4]==(1,2,FIRST)and s[5]==END,'section address or flags')
    loads=[p for p in segs if p[0]==1 and p[1]<=pos and pos+END<=p[1]+p[4]]
    require(len(loads)==1 and loads[0][6]==4,'read-only segment')
    p=loads[0]
    require(p[2]+pos-p[1]==p[3]+pos-p[1]==FIRST,'segment address')
    require(raw[pos:pos+END]==actual,'ELF and kernel disagree')
    syms={'native_boot_init_'+n:(FIRST+a,z-a)for n,a,z in RECORDS}
    syms[MEDIA_NAME]=(FIRST+STOP,END-STOP)
    require(len(GAPS)==len(CALLS)==11,'table count')
    tables=[]
    for (a,z),tag in zip(GAPS,CALLS):
        syms['native_boot_calls_'+tag]=(FIRST+a,z-a)
        tables.append(dict(name=tag,rom=hex(FIRST+a),ram=hex(RAM+a),slots=(z-a)//4))
    seen=set();relocs=set();entries=[];rows=[]
    for n,a,z in RECORDS:
        require(actual[a:z]==payload[a:z],'changed '+n)
        entries.append(dict(name=n,rom=hex(FIRST+a),ram=hex(RAM+a),size=z-a,sha256=sha(actual[a:z])))
    media=media_record(payload,actual)
    for t in secs:
        if t[1]==2:
            require(t[9]==16,'symbol size')
            for j in range(t[4],t[4]+t[5],16):
                si,a,length,info,vis,section=struct.unpack_from('<IIIBBH',raw,j)
                name=string(t[6],si)
                if name in syms:
                    require(name not in seen and info==17 and vis==0 and section==idx and syms[name]==(a,length),'table object '+name)
                    seen.add(name)
                elif info&15 in (1,2):
                    require(section!=idx and not FIRST<=a<FIRST+END,'unexpected object or code')
        elif t[1]in (4,9)and t[7]==idx:
            require(t[1]==4 and t[9]==12 and secs[t[6]][1]==2,'callback relocation type')
            symtab=secs[t[6]]
            for j in range(t[4],t[4]+t[5],12):
                pc,kind,add=struct.unpack_from('<IIi',raw,j)
                off=pc-FIRST
                require(off in providers and off not in relocs and kind&255==2 and add==0,'callback relocation')
                sym=kind>>8
                require(sym*16<symtab[5],'callback index')
                si,a,length,info,vis,section=struct.unpack_from('<IIIBBH',raw,symtab[4]+sym*16)
                name=string(symtab[6],si)
                wanted,orig=providers[off]
                require(wanted==name and info&15==2 and 0<section<sn and secs[section][2]&4 and
                        secs[section][3]<=a<secs[section][3]+secs[section][5],'callback symbol '+wanted)
                require(struct.unpack_from('<I',payload,off)[0]==orig,'stock slot '+name)
                require(struct.unpack_from('<I',actual,off)[0]==a,'linked slot '+name)
                rows.append(dict(rom=hex(pc),ram=hex(RAM+off),name=name,linked=hex(a),original=hex(orig)))
                relocs.add(off)
    require(relocs==providers.keys()and seen==syms.keys(),'partial startup data')
    size=sum(z-a for n,a,z in RECORDS)
    require(size==71412 and size+len(rows)*4==STOP,'typed byte count')
    return dict(source=SOURCE,source_sha256=DIGEST,records=entries,typed_bytes=size,
                player_header_sha256=PLAYER_HEADER_HASH,
                io_header_sha256=IO_HEADER_HASH,
                callback_source_sha256=TABLE_DIGEST,callback_header_sha256=HEADER_DIGEST,
                callback_ial_sha256=IAL_DIGEST,
                callback_tables=tables,callback_bytes=len(rows)*4,typed_total=STOP,
                callbacks=rows,relocation_bytes=4*len(rows),total_copy=END,
                private_record=media,named_object_bytes=END,assembly_payload_bytes=0,
                private_input_bytes=END-STOP,dictionary_label_bytes=len(dictionary_lookup_prefix()),local_label_bytes=sum(n for a,n in TEXT_FIELDS),functions_added=0)

# Each distinct boot callback is declared once. Re-check the header in
# the defining translation unit, including symbols absent from public headers.
CALLS=('framebuffer','input','gal_properties','gal_draw','gc_lifetime','gc_mem',
       'iso','gb2312','gbk','raw','vbf')
TABLE_SOURCE='boot_callback_tables.c'
TABLE_HEADER='native_boot_providers.h'
TABLE_DIGEST='8abae679f9e51ad442e12f2d846dec8aa80fb79a78a8937060542ea5c457fee8'
IAL_DIGEST='4818895700ea0fc11303e643c0ae94b41146f625e659b2ee4a325293bbe058ff'
HEADER_DIGEST='fa5173f1047a8ccd10126f7a3a80c7d9d8f2b510c0973fad6ae8d17da3a06ac1'
def compile_callbacks(src,out,clang,spec,extra=None):
    import re
    root=Path(src)if extra is None else Path(extra)
    source=root/TABLE_SOURCE;header=root/TABLE_HEADER
    require(sha(source.read_text('ascii').encode())==TABLE_DIGEST,'boot callback source')
    require(sha((Path(src)/'native_ial_record.h').read_text('ascii').encode())==IAL_DIGEST,'shared IAL callback record')
    decl=header.read_text('ascii')
    require(sha(decl.encode())==HEADER_DIGEST,'boot callback declarations')
    names={x[0]for x in slots(spec).values()}
    definitions={r['name']:r['source']for r in spec['functions']if r['name']in names}
    require(len(definitions)==len(names)==125,'unique providers')
    groups={}
    for name,owner in sorted(definitions.items()):
        require(Path(owner).name==owner and (Path(src)/owner).is_file(),'provider source')
        lines=[x for x in decl.splitlines()if re.search(r'\b'+re.escape(name)+r'\(',x)]
        require(len(lines)==1 and lines[0].endswith(';'),'declaration '+name)
        groups.setdefault(owner,[]).append(lines[0])
    args=[str(clang),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector',
          '-Werror','-Werror=incompatible-function-pointer-types','-Werror=incompatible-pointer-types',
          '-I',str(src)]
    for owner,lines in groups.items():
        # No owner object is emitted here. Type-only replay rejects drift in
        # the signatures, including return type, qualifiers and signedness.
        check='#include "'+owner+'"\n'+'\n'.join(lines)+'\n'
        subprocess.run(args+['-x','c','-','-fsyntax-only'],input=check.encode('ascii'),check=True)
    obj=Path(out)/'boot_callback_tables.o'
    subprocess.run(args+['-c',str(source),'-o',str(obj)],check=True)
    return obj
