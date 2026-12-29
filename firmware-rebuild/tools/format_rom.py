"""Fixed C33 floating-point and printf data including two isolated switch tables."""
from pathlib import Path
import hashlib,struct,subprocess
BASE=0x2000000
FIRST=0x2252470
LAST=0x225270c
SOURCE='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
HEADER='bdd052ff09f4c8e91d94743a10e78d58c135adbf7a9b083576f23052975fcf87'
REGIONS=(
    ('rom_format_limits','FormatLimits',0x2252470,0x22524d0,'56e2f55bcb0932e2cd02960aa63cdacd17a29716a167f4adc5ed38a6e4e1066f'),
    ('old_format_flags','OldFormatFlags',0x22524d0,0x2252514,'9c747b398598d3210dedd3546dd2692fe810976c2a32b4de7c24d770c7a4f290'),
    ('old_format_conversion','OldFormatConversions',0x2252514,0x2252664,'c17b1aedf7851b7952b6dcf1b8fe154af67437d2cf051f3e2affc24909516453'),
    ('rom_format_digits','FormatDigits',0x2252664,0x225270c,'712559e2e3192530ccf5c2457f1abc537162232c879180075f0a292f3a6c5a27'),
)
GAPS={'.'+n:(a,z)for n,k,a,z,d in REGIONS if n.startswith('old_')}
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError('format ROM: '+msg)
def declaration_source(original,src,*,omit_jump_tables=False):
    raw=Path(original).read_bytes()
    require(sha(raw)==SOURCE,'unknown local image')
    require(sha((Path(src)/'native_format_tables.h').read_bytes().replace(b'\r\n',b'\n'))==HEADER,'format header')
    lines=['#define BBK_DEFINE_FORMAT_ROM 1','#include "native_format_tables.h"',
           f'_Static_assert(BBK_FORMAT_LIMITS_ROM=={FIRST:#x}U,"format bank placement");']
    for n,k,a,z,digest in REGIONS:
        block=raw[64+a-BASE:64+z-BASE]
        require(sha(block)==digest,'original '+n)
        if '.'+n not in GAPS:continue
        if omit_jump_tables:continue
        pcs=','.join(f'{x:#x}U'for x, in struct.iter_unpack('<I',block))
        lines.append('ROM_DATA('+n+') const struct '+k+' native_'+n+'={{'+pcs+'}};')
    return ('\n'.join(lines)+'\n').encode('ascii')

def compile_data(original,src,out,clang,*,omit_jump_tables=False):
    declaration=declaration_source(original,src,omit_jump_tables=omit_jump_tables)
    obj=Path(out)/'native_format_tables.o'
    p=subprocess.run([str(clang),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector',
        '-Wall','-Wextra','-Werror','-I',str(src),'-x','c','-','-c','-o',str(obj)],input=declaration,stderr=subprocess.PIPE)
    if p.returncode:
        raise ValueError('format tables compiler: '+'\n'.join(x for x in p.stderr.decode(errors='replace').splitlines()if 'error:'in x))
    return obj
def cut(text):
    marker='.incbin "original-body.bin", 2434008, 852\n'
    require(text.count(marker)==1,'requires audio ROM split')
    return text.replace(marker,'.incbin "original-body.bin", 2434008, 152\n.section .native_after_runtime,"a",@progbits\n.incbin "original-body.bin", 2434828, 32\n')
def layout(text):
    anchor=' .native_after_audio : { *(.native_after_audio) }'
    require(text.count(anchor)==1 and '.native_after_runtime'not in text,'audio layout')
    rows=[anchor]
    for n,k,a,z,_ in REGIONS:
        require('.'+n+' :'not in text,'duplicate section')
        rows.extend([f' ASSERT(. == {a:#x}, "{n} start")',f' .{n} : {{ *(.{n}) }}',f' ASSERT(. == {z:#x}, "{n} end")'])
    rows.append(' .native_after_runtime : { *(.native_after_runtime) }')
    return text.replace(anchor,'\n'.join(rows))
def switches(source,op):
    from native_flow import Image
    mem=Image(source,BASE,BASE+0xe54,0x2099016,op)
    first,=mem.trace(0x20962e6)['switch_tables']
    require((first['jump'],first['address'],first['count'])==(0x2096384,0x22524d0,17),'first dispatch')
    # An independent register move fills this guard's delay slot, so the
    # generic trace intentionally leaves it unresolved. Verify this exact
    # sequence including the load, subtraction, bound and table address.
    words=((0x2414,()),(0x6654,()),(0x6934,(1,)),(0x11f2,(0,)),(0x2e86,()),
           (0x8c24,()),(0x22f5,(4393,1300)),(0x2254,()),(0x3044,()),(0x684,()))
    p=0x20967f4
    for word,ext in words:
        x=mem.decode(p)
        require((x.word,x.ext)==(word,ext),'format conversion switch')
        if p==0x20967fc:require(x.delayed and x.target==0x20969e2,'out-of-range conversion')
        if p==0x2096804:
            regs={15:0};mem.constant_step(x,regs)
            require(regs[5]==0x2252514,'conversion table base')
        p=x.end
    require(p==0x2096810,'conversion jump end')
    proof=[]
    for name,a,z,entry,end,count in (
        ('native_format_core',0x22524d0,0x2252514,0x20962e6,0x20967cc,17),
        ('native_format_conversion',0x2252514,0x2252664,0x20967cc,0x2096a4a,84)):
        p=entry;starts=set()
        while p<end:
            starts.add(p);p=mem.decode(p).end
        targets=struct.unpack_from('<'+str(count)+'I',source,a-BASE)
        require(p==end and a+4*count==z and set(targets)<=starts,'unaligned branch PC')
        proof.append(dict(provider=name,address=hex(a),slots=count,distinct_targets=len(set(targets)),function_pointers=False))
    return proof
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
    require(sum(x['size']for x in entries if not x['obsolete'])==264,'active byte count')
    return dict(header_sha256=HEADER,sections=entries,immutable_bytes=264,retired_branch_bytes=404,
                excluded_branch_bytes=404 if reduced else 0,resource_input_sha256=SOURCE,functions_added=0)
