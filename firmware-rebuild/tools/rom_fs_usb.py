"""Generate FAT NLS maps independently. Keep the other data tied to the pinned input."""
import hashlib,struct,subprocess,unicodedata
from pathlib import Path
from fixed_c_data_symbols import ELF32
SOURCE='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
HEADER='3db7461797a9fbceff7d09949e6786797cd5cf90f49bdcd1c83104cea2c950b3'
BASE=0x2000000
# Native names use the existing C declarations and ABS locations for the C probe.
# Private constants used only to describe adjacent fields have no probe binding.
OBJECTS=(
 ('native_fs_nls_ucs_header',0x2234544,20,'struct NativeNlsTable',''),
 ('native_fs_nls_ucs_count',0x2234558,4,'fn_u32',''),
 ('native_fs_nls_ucs_ranges',0x223455c,160,'fn_range','[10]'),
 ('native_fs_nls_ucs_reserved',0x22345fc,8,'fn_u32','[2]'),
 ('native_fs_nls_oem_header',0x2234604,20,'struct NativeNlsTable',''),
 ('native_fs_nls_oem_count',0x2234618,4,'fn_u32',''),
 ('native_fs_nls_oem_ranges',0x223461c,160,'fn_range','[10]'),
 ('native_fs_nls_oem_data',0x2234798,47880,'fn_u16','[23940]'),
 ('native_fs_nls_ucs_data',0x22402a0,54640,'fn_u16','[27320]'),
 ('native_usb_inquiry_data',0x224d848,36,'u8','[36]'),
 ('native_usb_mode_pages',0x224d86c,72,'u8','[72]'),
 ('native_usb_device_descriptor',0x224d8b4,20,'u8','[20]'),
 ('native_usb_string_descriptors',0x224d8c8,128,'struct NativeUsbStrings',''),
 ('native_usb_config_descriptor',0x224d948,28,'u8','[28]'),
 ('native_usb_alternate_descriptors',0x224d964,16,'u8','[16]'),
 ('native_volume_template',0x224d974,4128,'struct NativeVolumeTemplate',''),
 ('native_old_usb_bot',0x224e9d4,364,'u32','[91]'))
PRIVATE={'native_fs_nls_ucs_header','native_fs_nls_oem_header','native_fs_nls_ucs_reserved',
         'native_usb_string_descriptors','native_volume_template','native_old_usb_bot'}
SLOTS={name:a for name,a,*rest in OBJECTS if name not in PRIVATE}
POINTERS={0x2234544:'native_fs_nls_ucs_data',0x2234604:'native_fs_nls_oem_data'}
HASHES=(
 (0x234544,0x2346bc,'11eb04e8130585ff7f91964329f996c6907727841cab1e168e385e2720dbfbff'),
 (0x234798,0x2402a0,'29a8b8d7d85b1137d8eb3a1055d828aef4a51afc62aa20d4eac36115ff1dfb5c'),
 (0x2402a0,0x24d810,'02127fcbc847ebea41c00ba0e20fa029b642b8a68daebfc6ed8787e0785b9eee'),
 (0x24d848,0x24d974,'26c92dddf38e987062c19ed00f6dec4bfe17d77ec145e45a6c2385dfb851d0d7'),
 (0x24d974,0x24e994,'91b7ff8b4aac262311182858d3d2616e85fb946ca26653ff2cd114bda1550e61'),
 (0x24e9d4,0x24eb40,'ab42d2e29165fcfae6e876d46382c8ba7eda59cee5b202edaa510d40173f34f3'))
def sha(b):return hashlib.sha256(b).hexdigest()
def require(test,msg):
    if not test:raise ValueError('FS/USB ROM: '+msg)
def names(spec):
    for key,at in SLOTS.items():
        require(spec['bindings'].get(key)==hex(at)and key not in spec['imports'],'wrong private binding '+key)
    require(not PRIVATE.intersection(set(spec['bindings'])|set(spec['imports'])),'duplicate local ownership')
    return set(SLOTS)
def check(body):
    for a,b,p in HASHES:require(sha(body[a:b])==p,'changed fixed data '+hex(BASE+a))
    for a in POINTERS:
        off=a-BASE
        dest,size,unit1,unit2,layout,n=struct.unpack_from('<6I',body,off)
        require((dest,unit1,unit2)==(SLOTS[POINTERS[a]],2,2),'NLS base and element widths')
        require((layout,n)==((1,7)if a==0x2234544 else (2,2)),'NLS mode/count')
        end=0
        for i in range(10):
            last,first,start,amount=struct.unpack_from('<4I',body,off+24+i*16)
            if i>=n:
                require(not(last or first or start or amount),'nonempty unused NLS range')
                continue
            span=(last-first+1)if layout==1 else ((last>>8)-(first>>8)+1)*((last&255)-(first&255)+1)
            require(end==start and 0<amount==2*span,'NLS range coverage')
            end+=amount
        require(size==end,'NLS data size')
    for off,n,tag in [(0x24d8b4,18,1),(0x24d8c8,4,3),(0x24d8cc,18,3),(0x24d8e0,82,3),
                      (0x24d934,18,3),(0x24d948,9,2),(0x24d954,7,5),(0x24d95c,7,5),(0x24d964,9,4)]:
        require(body[off:off+2]==bytes([n,tag]),'USB descriptor '+hex(off+BASE))
    require(struct.unpack_from('<I',body,0x24d970)[0]==0x224d954 and body[0x24d968]==2,'alternate endpoint table')
    require(struct.unpack_from('<H',body,0x24d94a)[0]==32,'USB configuration wire size')
    require(body[0x24db72:0x24db74]==b'\x55\xaa' and not any(body[0x24db74:0x24e974]),'volume template')
    old=struct.unpack_from('<91I',body,0x24e9d4)
    require([i for i,x in enumerate(old)if x!=0x208564a]==[0,3,18,27,29,30,35,37,40,42,43,47,85,90],'obsolete BOT dispatch')
    require(all(0x20855a6<=x<0x2085754 and not x&1 for x in old),'BOT destination outside owner')

# GBK gives the reversible two-byte core. Extend the user-defined area
# and distinguish the system's one-way compatibility spellings on encode.
UCS_INTERVALS=((0x00a2,0x0451),(0x2010,0x2642),(0x3000,0x33d5),
               (0x4e00,0x9fa5),(0xe000,0xe864),(0xf900,0xfa2d),(0xfe20,0xffe5))
# Bounds as packed little-endian pairs. Low byte is the lead byte.
OEM_INTERVALS=((0x4081,0x7efe),(0x8081,0xfefe))
def nls_pairs():
    pairs={}
    vacant=[]
    for lead in range(0x81,0xff):
        for trail in range(0x40,0xff):
            if trail==0x7f:continue
            wire=(lead<<8)|trail
            try:pairs[wire]=ord(bytes((lead,trail)).decode('gbk'))
            except UnicodeDecodeError:vacant.append(wire)
    # Allocate the 13 x 94 and 7 x 96 user-defined rectangles first.
    # Other undefined pairs retain lead/trail order after those areas.
    def group(wire):
        lead,trail=divmod(wire,256)
        if (0xaa<=lead<=0xaf or lead>=0xf8)and trail>=0xa1:return 0
        if 0xa1<=lead<=0xa7 and trail<=0xa0:return 1
        return 2
    if len(pairs)!=21791 or [sum(group(k)==i for k in vacant)for i in range(3)]!=[1222,672,255]:
        raise ValueError('unexpected GBK private-use cells')
    for n,wire in enumerate(sorted(vacant,key=group)):
        pairs[wire]=0xe000+n
    if len(pairs)!=len(set(pairs.values())):raise ValueError('ambiguous OEM mapping')
    return pairs

# Additional best-fit forms observed in the system, expressed as Unicode
# replacements so that all byte encoding goes through the same GBK inverse.
FOLD={
    0xa2:0xffe0,0xa3:0xffe1,0xa5:0xffe5,0xa6:ord('|'),0xad:ord('-'),
    0xaf:0x02c9,0xb4:0x2032,0xd0:ord('D'),0xdd:ord('Y'),0xde:ord('T'),
    0xe2:ord('a'),0xf0:ord('e'),0xfd:ord('y'),0xfe:ord('t'),
    0x01c1:0x2225,0x203e:0xffe3,0x20ac:0x80,0x2218:0xb0,0x223c:0xff5e,
    # Compatibility ideograph before its subsequent Unicode correction.
    0xfa16:0x8c6c,
}
ENCLOSED={0x8ca1:0x8d22,0x52b4:0x52b3,0x76e3:0x76d1,0x8cc7:0x8d44,
          0x5354:0x534f,0x9069:0x9002,0x512a:0x4f18,0x9805:0x9879}
def nls_compatibility(point):
    if point in FOLD:return FOLD[point]
    if point in (0xaa,0xb2,0xb3,0xb5,0xb9,0xba):
        return ord(unicodedata.ucd_3_2_0.normalize('NFKC',chr(point)))
    # The original case folding omits N with acute/caron.
    if 0xc0<=point<=0x1db and point not in (0x0143,0x0147):
        simple=chr(point).lower()
        if len(simple)==1 and ord(simple)!=point:return ord(simple)
    if (0x3192<=point<=0x319f or 0x322a<=point<=0x3243 or
        0x3280<=point<=0x329d or 0x329f<=point<=0x32a2 or 0x32a9<=point<=0x32b0 or 0xf900<=point<=0xfa2d):
        folded=unicodedata.ucd_3_2_0.normalize('NFKC',chr(point))
        if 0x322a<=point<=0x3243 and folded.startswith('(') and folded.endswith(')'):
            folded=folded[1:-1]
        if len(folded)==1:
            code=ord(folded)
            if 0x322a<=point<=0x32b0:return ENCLOSED.get(code,code)
            return code
    return None

def nls_tables():
    pairs=nls_pairs();inverse={value:key for key,value in pairs.items()}
    def reverse(point):
        if point in inverse:return inverse[point]
        replacement=nls_compatibility(point)
        if replacement is not None and replacement<=0x80:return replacement<<8
        return inverse.get(replacement,0xa1f5)
    data={}
    for name,mode,address,ranges in (
        ('ucs',1,0x22402a0,UCS_INTERVALS),('oem',2,0x2234798,OEM_INTERVALS)):
        fields=bytearray();table=bytearray()
        for lo,hi in ranges:
            at=len(table)
            if mode==1:
                for code in range(lo,hi+1):
                    table.extend(struct.pack('>H',reverse(code)))
            else:
                for lead in range(lo&255,(hi&255)+1):
                    for trail in range(lo>>8,(hi>>8)+1):
                        table.extend(struct.pack('<H',pairs[(lead<<8)|trail]))
            fields.extend(struct.pack('<4I',hi,lo,at,len(table)-at))
        key='native_fs_nls_'+name+'_'
        data[key+'header']=struct.pack('<5I',address,len(table),2,2,mode)
        data[key+'count']=struct.pack('<I',len(ranges))
        data[key+'ranges']=bytes(fields).ljust(160,b'\0')
        data[key+'data']=bytes(table)
    data['native_fs_nls_ucs_reserved']=bytes(8)
    # Verify every generated word, including padding and unused ranges.
    # These are separate from the checks on the reference image in check().
    for low,high,expected in HASHES[:3]:
        records=[(addr-BASE,n,data[name])for name,addr,n,_,_ in OBJECTS[:9]if low<=addr-BASE<high]
        pos=low
        for at,n,block in records:
            require(at==pos and len(block)==n,'generated NLS field size or offset')
            pos+=n
        require(pos==high and sha(b''.join(block for at,n,block in records))==expected,
                'generated NLS mismatch '+hex(BASE+low))
    return data

def values(data):
    return '{'+','.join(map(str,data))+'}'
def initializer(sym,addr,typename,raw):
    if addr in POINTERS:
        return '{'+POINTERS[addr]+','+','.join(map(str,struct.unpack_from('<4I',raw,4)))+'}'
    if typename=='fn_range':
        return '{'+','.join(values(row) for row in struct.iter_unpack('<4I',raw))+'}'
    if sym.endswith('_count'):return str(struct.unpack('<I',raw)[0])
    if typename in ('fn_u32','u32','fn_u16'):
        return values(x for x, in struct.iter_unpack('<H' if typename=='fn_u16' else '<I',raw))
    if typename=='struct NativeUsbStrings':
        return '{'+','.join(values(raw[a:b])for a,b in ((0,4),(4,24),(24,108),(108,128)))+'}'
    if typename=='struct NativeVolumeTemplate':
        return '{'+values(raw[:512])+',{{0}},'+values(raw[4096:])+'}'
    require(typename=='u8','unknown initializer type')
    return values(raw)
def sec(sym):return '.rom_'+sym.removeprefix('native_')
def object_lines(sym,a,n,ty,suffix,raw):
    require(len(raw)==n,'wrong size '+sym)
    init=initializer(sym,a,ty,raw)
    return [f'__attribute__((used,aligned(4),section("{sec(sym)}"))) const {ty} {sym}{suffix}={init};',
            f'_Static_assert(sizeof({sym})=={n},"{sym} size");']

def nls_declarations():
    """C declarations for the two filename tables. No firmware input."""
    generated=nls_tables()
    lines=[]
    for sym,a,n,ty,suffix in OBJECTS[:9]:
        lines.extend(object_lines(sym,a,n,ty,suffix,generated.pop(sym)))
    require(not generated,'unexpected NLS definition')
    return lines

def declaration_source(source,src,*,omit_jump_tables=False):
    raw=Path(source).read_bytes()
    require(sha(raw)==SOURCE,'wrong pinned source')
    require(sha((src/'native_fs_usb_rom.h').read_bytes().replace(b'\r\n',b'\n'))==HEADER,'layout header changed')
    body=raw[64:];check(body)
    lines=['#include "native_fs_usb_rom.h"']
    lines.extend(nls_declarations())
    for sym,a,n,ty,suffix in OBJECTS[9:]:
        if omit_jump_tables and sym=='native_old_usb_bot':continue
        lines.extend(object_lines(sym,a,n,ty,suffix,body[a-BASE:a+n-BASE]))
    return ('\n'.join(lines)+'\n').encode('ascii')

def compile_data(source,src,out,clang,*,omit_jump_tables=False):
    declaration=declaration_source(source,src,omit_jump_tables=omit_jump_tables)
    obj=out/'native_fs_usb_rom.o'
    proc=subprocess.run([str(clang),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector',
        '-Wall','-Wextra','-Werror','-I',str(src),'-x','c','-','-c','-o',str(obj)],input=declaration,stderr=subprocess.PIPE)
    if proc.returncode:
        reasons=[s for s in proc.stderr.decode(errors='replace').splitlines()if 'error:'in s]
        raise ValueError('FS/USB ROM compiler rejected private input: '+'\n'.join(reasons))
    return obj
def replace(s,x,y):
    require(s.count(x)==1,'missing or duplicate marker '+x)
    return s.replace(x,y)
def cut(text):
    # Run after the assembly pass has recorded every typed USB provider.
    def binrow(a,b):return f'.incbin "original-body.bin", {a}, {b-a}'
    def asm(section):return '.section '+section+',"a",@progbits'
    text=replace(text,binrow(2162668,0x2346bc),binrow(2162668,0x234544))
    text=replace(text,asm('.native_rodata_tail_after_fs_geometry')+'\n'+binrow(0x234794,0x24e994),
        '\n'.join([asm('.rom_scan_anchor'),binrow(0x234794,0x234798),asm('.rom_after_nls'),binrow(0x24d810,0x24d848),asm('.rom_usb_transport_callbacks')]))
    return replace(text,binrow(0x24e9d4,0x24eb40),asm('.native_rodata_tail_after_fs_geometry'))
def layout(script):
    def place(section):return ' '+section+' : { *('+section+') }'
    def emit(rows):
        rules=[]
        for sym,a,n,_,_ in rows:
            rules+= [f' ASSERT(. == {a:#x}, "{sym} start")',place(sec(sym)),f' ASSERT(. == {a+n:#x}, "{sym} end")']
        return '\n'.join(rules)
    first=place('.native_rodata_tail_before_fs_geometry')
    last=place('.native_rodata_tail_after_fs_geometry')
    script=replace(script,first,first+'\n'+emit(OBJECTS[:7]))
    return replace(script,last,'\n'.join([place('.rom_scan_anchor'),emit(OBJECTS[7:9]),place('.rom_after_nls'),
        emit(OBJECTS[9:-1]),place('.rom_usb_transport_callbacks'),emit(OBJECTS[-1:]),last]))
def verify(path,body,rebuilt,probe=None):
    check(body)
    elf=ELF32(path.read_bytes());descriptors={};headers={};refs={}
    for sym,a,n,ty,ext in OBJECTS:
        matches=[r for r in elf.symbols if r['name']==sym]
        require(len(matches)==1 and matches[0]['value']==a and matches[0]['size']==n,'object extent '+sym)
        row=matches[0]
        require((row['type'],row['bind'],row['other'])==(1,1,0) and 0<row['shndx']<len(elf.sections),'non-object '+sym)
        section=elf.sections[row['shndx']]
        require(section['name']==sec(sym) and sum(r['name']==sec(sym)for r in elf.sections)==1,'section ownership '+sym)
        require((section['type'],section['flags'],section['align'],section['size'],section['address'])==(1,2,4,n,a),'bad data section '+sym)
        original=body[a-BASE:a+n-BASE]
        require(elf.payload(section)==original==rebuilt[a-BASE:a+n-BASE],'installed data differs '+sym)
        headers[row['shndx']]=a
        descriptors[sym]=dict(address=hex(a),bytes=n,sha256=sha(original),kind=ty+ext)
    byindex={(q['table'],q['index']):q for q in elf.symbols}
    for s in elf.sections:
        if s['type'] not in (4,9)or s['info']not in headers:continue
        require(s['type']==4 and s['size']==s['entsize']==12,'unexpected tail relocations')
        pc,info,addend=struct.unpack('<IIi',elf.payload(s))
        require(pc==headers[s['info']] and pc in POINTERS and pc not in refs,'unexpected NLS pointer')
        dest=byindex[s['link'],info>>8]
        require((info&255,addend,dest['name'],dest['value'])==(2,0,POINTERS[pc],SLOTS[POINTERS[pc]]),'wrong NLS relocation')
        refs[pc]=dest['name']
    require(refs==POINTERS,'missing NLS pointer')
    if probe is not None:
        p=ELF32(probe.read_bytes())
        for name,a in SLOTS.items():
            rows=[q for q in p.symbols if q['name']==name]
            require(len(rows)==1 and rows[0]['value']==a and rows[0]['shndx']==0xfff1 and rows[0]['type']==rows[0]['size']==0,'C probe binding '+name)
        require(not {q['name']for q in p.sections}.intersection(sec(k[0])for k in OBJECTS),'duplicate C probe data')
    for a,b in [(0x234794,0x234798),(0x24d810,0x24d848)]:
        require(body[a:b]==rebuilt[a:b],'opaque adjacent bytes changed')
    total=sum(row['bytes']for row in descriptors.values())
    require(total==107688 and len(descriptors)==17,'fixed data coverage')
    return dict(objects=descriptors,bytes=total,probe_bindings=len(SLOTS)if probe else 0,
        pointers={hex(k):v for k,v in refs.items()},nls_mapped_words=51260,unchanged_unclassified_bytes=60,
        old_BOT_switch_bytes_retained=364,template_client_known=False,source_sha256=SOURCE,header_sha256=HEADER)
