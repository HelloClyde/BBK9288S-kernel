"""Compile typed audio data from a verified local input using stdin only.
The single optional legacy row stores the old AudioOpen switch destinations.
No audio, coefficients or binary initializer files are distributed.
"""
from pathlib import Path
import hashlib,struct,subprocess
BASE=0x2000000
FIRST=0x224eb7c
LAST=0x22523d8
SOURCE='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
HEADER='cac08d07150435ea55e9e3c151a08e4698a6b435e830d57b73cb7735e6d8984e'
REGIONS=(
    ('rom_audio_metadata','AudioMetadata',0x224eb7c,0x224ebac,'24acb34d1a71beb405d4a4b9ad22b87c017af8245be9a13d402504dc24bee4b7'),
    ('old_audio_open','OldAudioOpen',0x224ebac,0x224ebcc,'3fd223386e142478f72650c8e47b72e0ef66007156ee6215343068dc3076362d'),
    ('rom_lyric_metadata','LyricMetadata',0x224ebcc,0x224ebe8,'b84580c884896bea29a13c566ff133b896a6bc1ebbd6140c83087c518f28d329'),
    ('rom_audio_mixer','AudioMixer',0x224ebe8,0x224ec74,'55c4b5201f66c32cd2b37bb74b4d7f2f568226ce4d3214b154626a84bb5af881'),
    ('rom_mpeg_headers','MpegHeaderTables',0x224ec74,0x224ef28,'39e1efdc8a8acc8a034ea284889ee1f3a2530011992a31e83d597ff6b06e241e'),
    ('rom_wav_metadata','WavMetadata',0x224ef28,0x224ef58,'dd0100d2a0856869b6cb56b1f9ac39895afaa72128e70a49bf110fcebfcb0f25'),
    ('rom_asf_identifiers','AsfIdentifiers',0x224ef58,0x224f338,'a05ed9b88a3823546d1374a3ef2549a152b75fcc8ada55214d14a5a23e8bf2aa'),
    ('rom_audio_files','AudioFileMetadata',0x224f338,0x224f3a0,'c2cc4210c12b568d432dfb16c37660da6e85b3dd5f37dc344a872ca601398057'),
    ('rom_speech_books','SpeechBooks',0x224f3a0,0x22523d0,'88badd5336723724c2f64dfbd0977492145415b711c3405c98f2e974754fd2d4'),
    ('rom_speech_lengths','SpeechLengths',0x22523d0,0x22523d8,'96cfcf1f93b86f6c69fde0609d4d73a17f29b32fa83b44424567e284cf4329e9'),
)
GAPS={'.old_audio_open':(0x224ebac,0x224ebcc)}
PCM=(4,'I',4,4,'I','H','H','I','I','H','H',4,'I')
SHAPES={
    'AudioMetadata':(36,4,4,4),
    'OldAudioOpen':(('I',)*8,),
    'LyricMetadata':(4,4,4,4,4,8),
    'AudioMixer':(('H',)*64,('H',)*6),
    'MpegHeaderTables':(('I',)*4,('I',)*4,((('I',)*16,)*3,)*3,(('I',)*4,)*3,(('I',)*3,)*3),
    'WavMetadata':(4,PCM),
    'AsfIdentifiers':((16,)*62,),
    'AudioFileMetadata':(4,8,('I',)*8,4,4,4,4,PCM),
    'SpeechBooks':((('h',)*10,)*8,('h',)*10,('h',)*10,
                   (('h',)*3,)*256,(('h',)*3,)*512,(('h',)*4,)*512,(('h',)*4,)*128,
                   ((('h',)*2,)*2,)*256,('h',)*49,'h',('h',)*65,'h',('h',)*64),
    'SpeechLengths':(('h',)*3,'h')}
def require(ok,msg):
    if not ok:raise ValueError('audio ROM: '+msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def initializer(kind,block):
    cursor=0
    def read(t):
        nonlocal cursor
        if isinstance(t,tuple):return '{'+','.join(read(i)for i in t)+'}'
        if isinstance(t,int):
            r=block[cursor:cursor+t];cursor+=t
            return '{'+','.join(map(str,r))+'}'
        x,=struct.unpack_from('<'+t,block,cursor);cursor+=struct.calcsize('<'+t)
        return str(x)+'U'if t=='I'else str(x)
    s=read(SHAPES[kind])
    require(cursor==len(block),'bad aggregate '+kind)
    return s
def validate_data(raw):
    require(sha(raw)==SOURCE,'wrong local input')
    payload=raw[64:];p=FIRST
    for n,k,a,z,digest in REGIONS:
        require(p==a<z and sha(payload[a-BASE:z-BASE])==digest,'unexpected '+n)
        p=z
    require(p==LAST and LAST-FIRST==14428,'bounds')
    require(payload[0x24ef2c:0x24ef58]==payload[0x24f374:0x24f3a0],'WAVE templates')
    require(struct.unpack_from('<4h',payload,0x2523d0)==(12,5,0,0),'packet sizes')
    require(struct.unpack_from('<H',payload,0x2522ca)[0]==struct.unpack_from('<H',payload,0x25234e)[0]==0,'speech padding')
    require(all(struct.unpack_from('<I',payload,0x24eed4+16*i+12)[0]==0 for i in range(3)),'reserved rates')
    return payload
def declaration_source(original,src,*,omit_jump_tables=False):
    source=validate_data(Path(original).read_bytes())
    require(sha((Path(src)/'native_audio_rom.h').read_bytes().replace(b'\r\n',b'\n'))==HEADER,'audio C layout')
    lines=['#include "native_audio_rom.h"']
    for n,k,a,z,_ in REGIONS:
        if omit_jump_tables and '.'+n in GAPS:continue
        init=initializer(k,source[a-BASE:z-BASE])
        lines.append(f'__attribute__((used,aligned(4),section(".{n}"))) const struct {k} native_{n}={init};')
    return ('\n'.join(lines)+'\n').encode('ascii')

def compile_data(original,src,out,clang,*,omit_jump_tables=False):
    declaration=declaration_source(original,src,omit_jump_tables=omit_jump_tables)
    obj=Path(out)/'native_audio_rom.o'
    p=subprocess.run([str(clang),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector',
        '-Wall','-Wextra','-Werror','-I',str(src),'-x','c','-','-c','-o',str(obj)],input=declaration,stderr=subprocess.PIPE)
    if p.returncode:
        errors='\n'.join(x for x in p.stderr.decode('utf8','replace').splitlines()if 'error:'in x)
        raise ValueError('audio data compilation failed '+errors)
    return obj
def cut(t):
    marker='.incbin "original-body.bin", 2419580, 15280\n'
    require(t.count(marker)==1,'expected stock audio marker')
    return t.replace(marker,'.section .native_after_audio,"a",@progbits\n.incbin "original-body.bin", 2434008, 852\n')
def layout(t):
    label=' .native_rodata_tail_after_fs_geometry : { *(.native_rodata_tail_after_fs_geometry) }'
    require(t.count(label)==1 and '.native_after_audio'not in t,'audio owner')
    rows=[label]
    for n,k,a,z,_ in REGIONS:
        require('.'+n+' :'not in t,'duplicate section')
        rows.extend([f' ASSERT(. == {a:#x}, "{n} start")',f' .{n} : {{ *(.{n}) }}',f' ASSERT(. == {z:#x}, "{n} end")'])
    rows.append(' .native_after_audio : { *(.native_after_audio) }')
    return t.replace(label,'\n'.join(rows))
def legacy_switch(source,op):
    from native_flow import Image
    mem=Image(source,BASE,BASE+0xe54,0x2099016,op)
    table,=mem.trace(0x2087cd8)['switch_tables']
    require(table['jump']==0x2087d8c and table['address']==0x224ebac and table['count']==8,'AudioOpen jump table')
    require(all(0x2087cd8<=a<0x208815e and mem.decode(a).base=='call'for a in table['targets']),'original branch targets')
    return dict(original_dispatch='0x2087d8c',switch_entries=8,provider='native_audio_Open',function_pointers=False)
def verify(elf,source,rebuilt,reduced=False):
    """Inspect section flags, every STT_OBJECT, PT_LOAD and installed bytes."""
    data=Path(elf).read_bytes()
    require(data[:6]==b'\x7fELF\x01\x01','ELF format')
    ph,sh=struct.unpack_from('<II',data,28)
    ps,pn,ss,sn,st=struct.unpack_from('<5H',data,42)
    require(ps==32 and ss==40 and st<sn,'ELF tables')
    secs=[struct.unpack_from('<10I',data,sh+j*ss)for j in range(sn)]
    segs=[struct.unpack_from('<8I',data,ph+j*ps)for j in range(pn)]
    def text(idx,off):
        p=secs[idx][4]+off
        return data[p:data.index(0,p,secs[idx][4]+secs[idx][5])].decode()
    names=[text(st,row[0])for row in secs]
    active={};entries=[];indices=set();seen=set()
    for name,kind,a,b,digest in REGIONS:
        n='.'+name;block=source[a-BASE:b-BASE];actual=rebuilt[a-BASE:b-BASE]
        require(sha(block)==digest,'wrong reference data '+n)
        if reduced and n in GAPS:
            require(n not in names and actual==bytes(b-a),'uncleared old table '+n)
            continue
        require(names.count(n)==1,'missing section '+n)
        idx=names.index(n);s=secs[idx];indices.add(idx)
        require(s[1:4]==(1,2,a) and s[5]==b-a,'not read-only PROGBITS '+n)
        off=s[4]
        loads=[p for p in segs if p[0]==1 and p[1]<=off and off+(b-a)<=p[1]+p[4]]
        require(len(loads)==1 and loads[0][6]==4,'not a read-only segment '+n)
        p=loads[0]
        require(p[2]+off-p[1]==p[3]+off-p[1]==a,'load address '+n)
        require(data[off:off+b-a]==actual==block,'data changed '+n)
        active['native_'+name]=(a,b-a,17,idx)
        entries.append(dict(section=n,address=hex(a),size=b-a,type=kind,sha256=digest,obsolete=n in GAPS))
    for table in secs:
        require(table[1]not in (4,9)or table[7]not in indices,'relocation in data')
        if table[1]!=2:continue
        require(table[9]==16,'symbol stride')
        for off in range(table[4],table[4]+table[5],16):
            j,a,size,info,other,idx=struct.unpack_from('<IIIBBH',data,off)
            name=text(table[6],j)
            if name in active:
                require(name not in seen and active[name]==(a,size,info,idx),'wrong object '+name)
                seen.add(name)
            elif info&15 in (1,2):
                require(idx not in indices and not(FIRST<=a<LAST),'unexpected data symbol '+name)
    require(seen==active.keys(),'incomplete objects')
    require(sum(x['size']for x in entries if not x['obsolete'])==14396,'active byte count')
    return dict(header_sha256=HEADER,sections=entries,immutable_bytes=14396,retired_branch_bytes=32,
                excluded_branch_bytes=32 if reduced else 0,resource_input_sha256=SOURCE,functions_added=0)
