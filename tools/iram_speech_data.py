"""Typed, local-input-only IRAM speech state and tables. The compiler
receives field initializers on stdin. Do not save or publish coefficients.
"""
from pathlib import Path
import hashlib,struct,subprocess,re
FIRST,CONSTS,LAST=0x2916,0x2dbc,0x3194
OFF=0x14f6
NAME='native_speech_layout.h'
OBJECT='speech_iram_data.o'
HEADER='7479991e080af6c30598819aeac059daa783350d68c18158c4499ad1f5fe33a4'
SOURCE='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
DIGEST='c636c0425f7153a121f40aa02e0db642fa5bc81c5210bf86c66a312bd4b401c7'
REGIONS=(
    ('speech_initial_state','.speech_reset_data',FIRST,1190,'a38c760be616943c55a688574a33d3eefab8fecab371dbf5bce18989f81df740'),
    ('speech_tables','.speech_table_data',CONSTS,984,'f21f6d512317d13fd1819b945319e08f006b2a2bb14543e0f37e2fee4c57397a'))
FIELDS=(
    ('pulse_positions',0x2dd0,16),('predictor_weights',0x2df0,4),('auxiliary_weights',0x2df8,4),
    ('field_counts',0x2e00,2),('voiced_widths',0x2e04,17),('sid_widths',0x2e28,5),
    ('bit_counts',0x2e34,2),('auxiliary_counts',0x2e3c,2),('voiced_order',0x2e44,95),('sid_order',0x2f04,35),
    ('initial_lsf',0x2f4c,10),('initial_lsp',0x2f60,10),('dtx_delta',0x2f74,10),('dtx_offset',0x2f88,2),
    ('inverse_sqrt',0x2f8c,49),('log2_values',0x2ff0,33),('dispersion_low',0x3034,40),
    ('dispersion_mid',0x3084,40),('exp2_values',0x30d4,33),('pitch_interpolation',0x3118,61))
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,why):
    if not ok:raise ValueError('speech data: '+why)
def fields(data):
    require(len(data)==LAST-FIRST and sha(data)==DIGEST,'unverified local overlay')
    pointers=struct.unpack_from('<4I',data,CONSTS-FIRST)
    require(pointers==(0x2e04,0x2e28,0x2e44,0x2f04),'width and permutation addresses')
    covered=bytearray(len(data));covered[CONSTS-FIRST:CONSTS-FIRST+16]=bytes([1])*16
    arrays={}
    for n,a,c in FIELDS:
        i=a-FIRST;z=i+2*c
        require(i>=CONSTS-FIRST+16 and z<=len(data)and not any(covered[i:z]),'field collision')
        covered[i:z]=bytes([1])*(z-i)
        arrays[n]=struct.unpack_from('<'+'h'*c,data,i)
    require(not any(v for i,v in enumerate(data)if not covered[i]),'nonzero reset, reserved or pad')
    for i,group in enumerate(('voiced','sid')):
        widths=arrays[group+'_widths'];order=arrays[group+'_order']
        require(arrays['field_counts'][i]==len(widths)and
                arrays['bit_counts'][i]==len(order)==sum(widths)and
                sorted(order)==list(range(len(order))),'inconsistent packet field layout')
    return arrays
def declaration_source(original,src):
    # The fixed original is a local build input. Only the 2174-byte speech
    # tail participates, not compressed audio, sound assets or sample data.
    raw=Path(original).read_bytes()
    require(sha(raw)==SOURCE,'wrong input')
    header=Path(src)/NAME
    require(sha(header.read_bytes().replace(b'\r\n',b'\n'))==HEADER,'unexpected data declaration')
    data=raw[64+FIRST+OFF:64+LAST+OFF]
    arrays=fields(data)
    text='''#include "native_speech_layout.h"
__attribute__((used,aligned(2),section(".speech_reset_data")))
const struct SpeechInitialState speech_initial_state={0};

#define INSTALLED(member) ((const short *)(0x2dbcu+offsetof(struct SpeechTables,member)))
__attribute__((used,section(".speech_table_data")))
const struct SpeechTables speech_tables={
    .widths={INSTALLED(voiced_widths),INSTALLED(sid_widths)},
    .permutations={INSTALLED(voiced_order),INSTALLED(sid_order)},
'''
    for n,values in arrays.items():
        text+='    .'+n+'={'+','.join(map(str,values))+'},\n'
    text+='};\n'
    return text.encode('ascii')

def compile_data(original,src,out,clang):
    declaration=declaration_source(original,src)
    obj=Path(out)/OBJECT
    result=subprocess.run([str(clang),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector',
                         '-Wall','-Wextra','-Werror','-I',str(src),'-x','c','-','-c','-o',str(obj)],
                          input=declaration,stderr=subprocess.PIPE)
    if result.returncode:
        # Never print generated lines into logs.
        message='\n'.join(x for x in result.stderr.decode('utf8','replace').splitlines()if 'error:'in x)
        raise ValueError('speech data compiler rejected the private initializer: '+message)
    return obj
def cut(text):
    marker='.section .native_after_speech_0,"ax",@progbits\n'
    require(text.count(marker)==1,'speech assembly owner')
    left,right=text.split(marker)
    words=right.splitlines(keepends=True);count=(LAST-FIRST)//2
    require(len(words)>count and all(re.match(r'^ [^\n]+ ; '+format(0x2000000+OFF+FIRST+2*i,'08x')+r' ',w)
                                      for i,w in enumerate(words[:count])),'missing source words')
    rest=''.join(words[count:])
    require(' ; 0200468a 'in ''.join(words[count:count+5]),'reset boundary')
    return left+marker+rest
def layout(t,whole):
    if whole:
        anchor=' .native_after_speech_0 : { *(.native_after_speech_0) }'
        require(t.count(anchor)==1,'owner')
        t=t.replace(anchor,' ASSERT(. == 0x2003e0c, "speech tables start")\n . = 0x200468a;\n'+anchor)
    marker=' /DISCARD/ :'
    require(t.count(marker)==1,'linker end')
    for n,section,a,size,_ in REGIONS:
        require(section not in t and n+' ='not in t,'duplicate table')
        load=0x2000000+OFF+a
        rule=f''' {section} {a:#x} : AT({load:#x}) {{ KEEP(*({section})) }}
 ASSERT(LOADADDR({section}) == {load:#x}, "speech data load")
 ASSERT(SIZEOF({section}) == {size}, "speech data size")
 ASSERT({n} == {a:#x}, "speech object")
'''
        t=t.replace(marker,rule+marker)
    return t
def inspect(elf):
    data=Path(elf).read_bytes()
    require(data[:6]==b'\x7fELF\x01\x01','ELF type')
    po,so=struct.unpack_from('<II',data,28)
    ps,pn,ss,sn,st=struct.unpack_from('<5H',data,42)
    secs=[struct.unpack_from('<10I',data,so+i*ss)for i in range(sn)]
    segs=[struct.unpack_from('<8I',data,po+i*ps)for i in range(pn)]
    def name(table,at):
        start=secs[table][4]+at
        return data[start:data.index(0,start)].decode()
    indices={};expected={};seen=set();records=[];block=bytearray()
    for n,section,a,size,digest in REGIONS:
        (i,s),=[(j,row)for j,row in enumerate(secs)if name(st,row[0])==section]
        require(s[1:4]==(1,2,a)and s[5]==size,'expected non-executable data section '+section)
        off=s[4];load=0x2000000+OFF+a
        segment,=[r for r in segs if r[0]==1 and r[1]<=off and off+size<=r[1]+r[4]]
        require(segment[2]+off-segment[1]==a and segment[3]+off-segment[1]==load and segment[6]==4,'wrong load '+section)
        piece=data[off:off+size]
        require(sha(piece)==digest,'data pin '+section)
        indices[n]=i;expected[n]=(a,size,17,i);block.extend(piece)
        records.append(dict(name=n,section=section,VMA=hex(a),LMA=hex(load),bytes=size,sha256=digest))
    for tab in secs:
        require(tab[1]not in (4,9)or tab[7]not in indices.values(),'unexpected table relocation')
        if tab[1]!=2:continue
        for p in range(tab[4],tab[4]+tab[5],tab[9]):
            k,at,size,info,other,idx=struct.unpack_from('<IIIBBH',data,p)
            n=name(tab[6],k)
            if n in indices:
                require(n not in seen and (at,size,info,idx)==expected[n],'STT_OBJECT '+n)
                seen.add(n)
            elif info&15 in (1,2):
                require(idx not in indices.values()and not(FIRST<=at<LAST or FIRST<=at-0x2000000-OFF<LAST),'unexpected symbol')
    require(seen==indices.keys(),'missing table')
    fields(block)
    return bytes(block),dict(sha256=sha(block),sections=records,fields=len(FIELDS),new_functions=0,source_header=NAME,
                             header_pin=HEADER,consumes_only_verified_local_data=True)
def extract(binary,full):
    start=FIRST+OFF-0x1b9c
    section,_=inspect(binary.with_suffix('.elf'))
    require(full[start:start+len(section)]==section,'prelink gap')
    full[start:start+len(section)]=bytes(len(section))
def verify(elf,probe,stock,rebuilt):
    block,proof=inspect(elf)
    a,z=FIRST+OFF,LAST+OFF
    require(block==inspect(probe)[0]==stock[a:z]==rebuilt[a:z],'probe, stock or rebuilt data changed')
    return proof
