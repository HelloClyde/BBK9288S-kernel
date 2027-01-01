"""Typed local-only clock, input and drawing data. No resource file is emitted."""
from pathlib import Path
import hashlib,math,re,struct,subprocess
SOURCE='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
HEADER='da3e5bd09c6b8d31b47c2d8b8268e6fc0e994586095b0b2a5d469754f88343c2'
BASE=0x2000000
# Only the historical 32-bit branch addresses are optional. They have no
# function-pointer type and are retained verbatim in a normal build.
REGIONS=(
(599,'rom_clock_display','RomClockDisplay',0x2099016,0x2099080,'0d750bce79fe83d2cff56fb68054dbc8c8c63b59d98b07e523186bf42ca85355'),
(599,'old_map_color','OldColorBranches',0x2099080,0x2099100,'8689af48e6cb734eef29092545adabaa7b4f6cc97a3353d26753a732214918c3'),
(599,'rom_input_resources','RomInputResources',0x2099100,0x2099338,'b1f9372e01dfb922ca51ad2062d2ed283889def6a16a20b751d8a6d62f338ecd'),
(599,'old_button_draw','OldButtonBranches',0x2099338,0x20993e8,'67e3c0cce28284f18968d766ecb1593fed3030b44fc4a093737936554269b6ea'),
(601,'rom_edit_resources','RomEditResources',0x20994e0,0x2099810,'d0ca8d454688162e9da578ab0ab8076b97a239d360c0e5effcbdf996180cce29'),
(601,'old_listbox','OldListBranches',0x2099810,0x209983c,'5002306c66ab928eabf518224d8bdaad97a35a86aad2f735c96b651a5e795620'),
(601,'rom_multiedit_names','RomMultiEditNames',0x209983c,0x2099854,'af0667bb3b571b6b9dc7240ff38cf7b6791adbda607ee717f6f751604360bc91'),
(603,'rom_progress_names','RomProgressNames',0x2099a2c,0x2099a6c,'d4017229a014ec72ede31ec862470d02435b0dec428d3849d4aeba21504efc1d'),
(605,'rom_tree_names','RomTreeNames',0x2099aa8,0x2099abc,'3006655b5614a1e4e9284ba557085d80808577237087ded510d08ff86709ae08'),
(607,'old_pixel_paths','OldPixelBranches',0x2099b28,0x2099c28,'e9060e16dbff8817deafd070e73b3ac1f20d026fe87f60ca5fae858e1289619c'),
(607,'rom_drawing_resources','RomDrawingResources',0x2099c28,0x209a000,'d4fb36d9ec42e582cad82c13e87c5005f150cfa9221991ecca608b1776f81993'))
# The calendar and negative-x pixel masks still read these 128 bytes.
# Keep the typed read-only object in both layouts, without enabling any calls.
HISTORIC={'.'+n:(a,b)for _,n,_,a,b,_ in REGIONS if n.startswith('old_')}
CLOCK_REGION='.old_map_color'
GAPS={k:v for k,v in HISTORIC.items() if k!=CLOCK_REGION}
GROUPS={k:tuple(q for q in REGIONS if q[0]==k)for k in (599,601,603,605,607)}
# Nested tuples mirror the C aggregates. Integer lengths are byte arrays.
IMAGE=tuple('HHBBHHHI')
DRAW=((3,)*16,4,24,36,36,36,36,40,36)
SHAPES={
    'RomClockDisplay':('H',(tuple('H'*13),)*2,tuple('BBBBHH'),tuple('HBBBB'),'H',4,8,16,4,4),
    'RomInputResources':(16,59,57,59,'B',41,3,41,71,(7,)*25,'B',(('H','H'),)*3,8,16,8),
    'RomEditResources':(12,36,8,4,8,8,8,24,28,IMAGE,(4,)*32,IMAGE,(8,)*64,8),
    'RomMultiEditNames':(8,8,4,4),'RomProgressNames':(16,40,8),'RomTreeNames':(8,12),
    'RomDrawingResources':(DRAW,DRAW,tuple('d'*49)),
    'OldColorBranches':(tuple('I'*32),),
    'OldButtonBranches':tuple(tuple('I'*i)for i in (12,8,12,12)),
    'OldListBranches':(tuple('I'*11),),'OldPixelBranches':(tuple('I'*32),)*2}
def sha(data):return hashlib.sha256(data).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError('ROM tail: '+msg)
def initializer(kind,data):
    cursor=0
    def read(fmt):
        nonlocal cursor
        if isinstance(fmt,tuple):return '{'+','.join(read(item)for item in fmt)+'}'
        if isinstance(fmt,int):
            b=data[cursor:cursor+fmt];cursor+=fmt
            return '{'+','.join(map(str,b))+'}'
        x,=struct.unpack_from('<'+fmt,data,cursor);cursor+=struct.calcsize('<'+fmt)
        return x.hex() if fmt=='d' else str(x)
    init=read(SHAPES[kind])
    require(cursor==len(data),'aggregate length '+kind)
    return init
def validate_data(raw):
    require(sha(raw)==SOURCE,'wrong factory input')
    body=raw[64:]
    for k,rows in GROUPS.items():
        pos=rows[0][3]
        for owner,n,kind,a,b,digest in rows:
            block=body[a-BASE:b-BASE]
            require(a==pos and a<b and sha(block)==digest,'layout or digest '+n)
            if '.'+n in HISTORIC:
                require(all(0x2000e54<=x<0x2099016 and not x&1 for x, in struct.iter_unpack('<I',block)),'unaligned old branch')
            pos=b
    require(HISTORIC[CLOCK_REGION]==(0x2099080,0x2099100),'clock data moved')
    require(len(GAPS)==3 and sum(b-a for a,b in GAPS.values())==476,'retired span')
    require(body[0x99c28:0x99d50]==body[0x99d50:0x99e78],'bitmap tables differ')
    require(all(abs(x-math.sin(math.radians(i)))<1e-6 for i,x in enumerate(struct.unpack_from('<91d',body,0x99e78))),'sine continuation')
    for p,w in [(0x99568,16),(0x995f8,32)]:
        require(struct.unpack_from('<HHI',body,p+8)==(w,2*w,w*w//2)and body[p+5]==2,'listbox image dimensions')
    return body
def declaration_source(original,src,*,omit_jump_tables=False):
    body=validate_data(Path(original).read_bytes())
    require(sha((Path(src)/'native_rom_tail.h').read_bytes().replace(b'\r\n',b'\n'))==HEADER,'layout header')
    lines=['#include "native_rom_tail.h"']
    for _,name,kind,a,b,_ in REGIONS:
        if omit_jump_tables and '.'+name in GAPS:continue
        init=initializer(kind,body[a-BASE:b-BASE])
        lines.append(f'__attribute__((used,aligned({2 if a&2 else 4}),section(".{name}"))) const struct {kind} native_{name}={init};')
    return ('\n'.join(lines)+'\n').encode('ascii')

def compile_data(original,src,out,clang,*,omit_jump_tables=False):
    declaration=declaration_source(original,src,omit_jump_tables=omit_jump_tables)
    obj=Path(out)/'native_rom_tail.o'
    result=subprocess.run([str(clang),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Wall','-Wextra','-Werror',
                           '-I',str(src),'-x','c','-','-c','-o',str(obj)],input=declaration,stderr=subprocess.PIPE)
    if result.returncode:
        msg='\n'.join(x for x in result.stderr.decode('utf8','replace').splitlines()if 'error:'in x)
        raise ValueError('ROM tail compiler rejected the private initializer: '+msg)
    return obj
def cut(text):
    for owner,rows in GROUPS.items():
        mark=f'.section .recovered_{owner:04d},"ax",@progbits\n'
        require(text.count(mark)==1,'assembly owner '+str(owner))
        left,right=text.split(mark)
        old,separator,more=right.partition('.section ')
        words=old.splitlines()
        start=rows[0][3];length=rows[-1][4]-start
        require(len(words)*2==length and all(re.match(r'^ [^;]+; '+format(start+2*i,'08x')+r' ',ln)for i,ln in enumerate(words)),'legacy words '+str(owner))
        text=left+separator+more
    return text
def layout(script):
    for owner,rows in GROUPS.items():
        label=f'.recovered_{owner:04d}'
        marker=' '+label+' : { *('+label+') }'
        require(script.count(marker)==1,'owner layout '+label)
        rules=[]
        for _,name,_,a,b,_ in rows:
            require('.'+name+' :'not in script,'duplicate placement')
            # Preserve outer per-module ASSERTs. A reduced link may replace
            # only a historical row with an exact address skip of equal extent.
            rules.extend([f' ASSERT(. == {a:#x}, "{name} start")',f' .{name} : {{ *(.{name}) }}',f' ASSERT(. == {b:#x}, "{name} end")'])
        script=script.replace(marker,'\n'.join(rules))
    return script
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
    require(all(f'.recovered_{owner:04d}'not in names for owner in GROUPS),'legacy section survived')
    for _,name,kind,a,b,digest in REGIONS:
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
                require(idx not in indices and not(0x2099016<=a<0x209a000),'unexpected data symbol '+name)
    require(seen==active.keys(),'incomplete objects')
    require(sum(x['size']for x in entries if not x['obsolete'])==2710,'active byte count')
    return dict(header_sha256=HEADER,sections=entries,immutable_bytes=2710,retired_branch_bytes=476,
                excluded_branch_bytes=476 if reduced else 0,resource_input_sha256=SOURCE,functions_added=0)
