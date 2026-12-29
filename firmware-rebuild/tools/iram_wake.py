"""Seven audited C33 wake entries in the power overlay. Whole image only.
Keep the 20-byte state. Never assign an interrupt vector to the previously dormant entry.
"""
from pathlib import Path
import hashlib,struct,re
OFFSET=0x1fffa54
FIRST,LAST=0x1414,0x1584
SOURCE='launcher_iram_wake.c'
SOURCE_HASH='fb20d16d33d09c2361d2534726ba9a4331186e453e8360c0a525106a0f8d2757'
COMPILED='97dd7621c688c082381b1221d70e034ff03526d64e710b77c78f0c2c53da8f05'
PREFIX='native_launcher_iram_'
# VMA, end of slot, machine bytes, push bytes excluding hardware frame,
# inline instruction bytes, SHA-256 of the section with no relocation.
REGIONS={
PREFIX+'DefaultIRQ':(0x1414,0x1422,14,4,4,'2aeff1c75ee4769534907f719139eae769ee0ca6b4b8ac9338c92a9f1ca9b283'),
PREFIX+'WakeIRQ7':(0x1422,0x1430,14,4,4,'12ef712f8dd0328cd6db08329c4e60f488ece136362c8582a7acd7de5f237722'),
PREFIX+'KeyIRQ':(0x1430,0x1446,22,8,6,'21476ee9a9afed736d4817586b0a0b089857c2a8eacedae1cd415b50a06f9799'),
PREFIX+'Reason4IRQ':(0x1446,0x1454,14,4,4,'4229f17368d969d9c599f7fd9826a6b16aaee967c4f6a82c7223f4111e2d4970'),
PREFIX+'RtcIRQ':(0x1454,0x153c,188,64,24,'06424086cb6d0b69e3aac7d621ae36ac960e93243528cec63cb46f5b1243de64'),
PREFIX+'Delay4000':(0x153c,0x1562,38,0,20,'2b18665762075be110c4903405dab945072bf79e02070aad405b3f036b8fbd49'),
PREFIX+'Delay4':(0x1562,0x1584,34,0,24,'1bab075445c4a2476bb62baf1442cd0652775f6e61e71e369b08288688f39720'),
}
PROFILE=[dict(name=n,start=hex(a+OFFSET),end=hex(z+OFFSET),source=SOURCE,fixed_wake_entry=hex(a),
              cpu_boundary=dict(kind='iram_'+n[len(PREFIX):]),**{'return':'context_transfer' if frame else 'void'})
         for n,(a,z,size,frame,*_)in REGIONS.items()]
# This is an executed-in-isolation register/RETI contract, not a new
# vector slot. The active vector assignments remain independently pinned.
UNASSIGNED=PREFIX+'Reason4IRQ'
next(x for x in PROFILE if x['name']==UNASSIGNED)['no_known_vector']=True
COPIED={a+OFFSET:(target+OFFSET,word,(8184,e)) for a,target,word,e in (
 (0x1630,0x153c,0x1c84,8191),(0x170c,0x153c,0x1c16,8191),
 (0x1742,0x153c,0x1dfb,8190),(0x1758,0x153c,0x1df0,8190),(0x1770,0x153c,0x1de4,8190),
 (0x1d66,0x1562,0x1dfc,8187),(0x1f32,0x153c,0x1d03,8187))}
def sha(b):return hashlib.sha256(b).hexdigest()
def require(test,message):
    if not test:raise ValueError('IRAM wake: '+message)
def active(spec):
    rows=[f for f in spec['functions']if f['name']in REGIONS or 'fixed_wake_entry'in f]
    if not rows:return False
    require(rows==PROFILE and any('fixed_power_entry'in f for f in spec['functions']),'unexpected owner')
    for f in spec['functions']:
        if f not in rows:
            require(int(f['end'],0)<=OFFSET+0x1400 or int(f['start'],0)>=OFFSET+LAST,'overlap')
    for ns in ('imports','bindings'):
        for n,value in spec[ns].items():
            require(n not in REGIONS,'duplicate binding')
            if value.startswith('0x'):
                a=int(value,16)
                require(not(0x1400<=a<LAST or 0x1400<=a-OFFSET<LAST),'unclassified binding')
    return True
def verify_intra_overlay(ins,destinations):
    target,word,ext=COPIED[ins.address]
    require(ins.relative and ins.base=='call'and (ins.target,ins.word,ins.ext)==(target,word,ext)
            and destinations.get(target)==target-OFFSET,'delay call in replaced power overlay')
def trim(prefix):
    lines=prefix.splitlines(keepends=True)
    words=lines[-194:]
    require(len(words)==194 and all(re.match(r'^ [^\n]+ ; '+format(OFFSET+0x1400+2*i,'08x')+r' ',line)for i,line in enumerate(words)),'power prefix split')
    return ''.join(lines[:-194]+words[:10])
def layout(text,whole):
    if whole:
        at=' ASSERT(. == 0x2000fd8, "IRAM power load start")'
        require(text.count(at)==1,'whole linker ownership')
        text=text.replace(at,''' ASSERT(. == 0x2000e68, "wake state changed")
 . = 0x2000fd8;
'''+at)
    anchor=' /DISCARD/ :'
    require(text.count(anchor)==1,'linker insertion')
    for n,(a,z,size,*_)in REGIONS.items():
        sec='.c_'+n
        require(not re.search(re.escape(sec)+r'\b',text)and n+' ='not in text,'duplicate wake owner')
        text=text.replace(anchor,f''' OVERLAY {a:#x} : AT({a+OFFSET:#x}) {{ {sec} {{ KEEP(*({sec})) }} }}
 ASSERT(LOADADDR({sec}) == {a+OFFSET:#x}, "wake load")
 ASSERT(SIZEOF({sec}) == {size}, "wake extent")
 ASSERT({n} == {a:#x}, "wake entry")
'''+anchor)
    return text
def inspect(elf):
    import iram_speech as speech
    data=Path(elf).read_bytes()
    require(data[:6]==b'\x7fELF\x01\x01','ELF type')
    po,so=struct.unpack_from('<II',data,28)
    ps,pn,ss,sn,st=struct.unpack_from('<5H',data,42)
    secs=[struct.unpack_from('<10I',data,so+i*ss)for i in range(sn)]
    segs=[struct.unpack_from('<8I',data,po+i*ps)for i in range(pn)]
    def name(table,at):
        start=secs[table][4]+at
        return data[start:data.index(0,start)].decode()
    block=bytearray(LAST-FIRST);indices={};functions=set();records=[]
    for n,(a,z,size,frame,assembly,digest) in REGIONS.items():
        (idx,sec),=[(i,s) for i,s in enumerate(secs)if name(st,s[0])=='.c_'+n]
        require(sec[1:4]==(1,6,a) and sec[5]==size,'section extent '+n)
        slot=sec[4]
        load,=[r for r in segs if r[0]==1 and r[1]<=slot and slot+size<=r[1]+r[4]]
        require(load[2]+slot-load[1]==a and load[3]+slot-load[1]==a+OFFSET and load[6]==5,'load mapping '+n)
        code=data[slot:slot+size]
        require(sha(code)==digest,'machine template '+n)
        indices[n]=idx;block[a-FIRST:a-FIRST+size]=code
        records.append(dict(name=n,VMA=hex(a),LMA=hex(a+OFFSET),section='.c_'+n,bytes=size,sha256=digest,stack=frame))
    for tab in secs:
        require(tab[1]not in (4,9) or tab[7]not in indices.values(),'unexpected outgoing relocation')
        if tab[1]!=2:continue
        for p in range(tab[4],tab[4]+tab[5],tab[9]):
            k,at,length,info,other,idx=struct.unpack_from('<IIIBBH',data,p)
            n=name(tab[6],k)
            if n in REGIONS:
                require(n not in functions and (at,length,info,idx)==(REGIONS[n][0],REGIONS[n][2],18,indices[n]),'ELF function '+n)
                functions.add(n)
            elif info&15==2:
                require(idx not in indices.values()and not(0x1400<=at-OFFSET<LAST),'alias into wake slot')
                if 0x1400<=at<LAST:
                    require(n in speech.REGIONS and info==18 and idx<sn and name(st,secs[idx][0])=='.c_'+n and
                            (at,length)==(speech.REGIONS[n][0],speech.REGIONS[n][2]),'unclassified speech alias')
    require(functions==REGIONS.keys(),'missing function')
    return bytes(block),records
def verify_image(elf,probe,stock,rebuilt,expected):
    block,_=inspect(elf)
    require(block==inspect(probe)[0],'probe mismatch')
    for a,z,*_ in REGIONS.values():
        i,j=a+OFFSET-0x2000000,z+OFFSET-0x2000000
        require(stock[i:j]==expected[i:j],'overlap')
        expected[i:j]=block[a-FIRST:z-FIRST]
    require(rebuilt[0xe54:0xfd8]==expected[0xe54:0xfd8] and sha(expected[0xe54:0xfd8])==COMPILED,'unexpected staging')
def instruction_owners(code,name):
    tag='\n'+name+':'
    require(code.count(tag)==1,'wake IRQ symbol '+name)
    inline=False;rows=[]
    for line in code.split(tag,1)[1].splitlines():
        op=' '.join(line.partition(';')[0].split())
        if line.strip()==';APP':inline=True
        elif line.strip()==';NO_APP':inline=False
        elif op.startswith('.size'):break
        elif op and not op.endswith(':'):rows.append((inline,op))
    require(not inline,'unterminated inline IRQ '+name)
    return rows

def wake_producer(code):
    # Other than POPN/RETI only compiler-emitted operations are allowed.
    # Both byte-store operands must be R0. No scratch register survives.
    for label,cause in (('DefaultIRQ',1),('WakeIRQ7',2),('Reason4IRQ',4)):
        n=PREFIX+label
        require(instruction_owners(code,n)==[
            (False,'pushn %r0'),(False,'ext 252'),(False,f'ld.w %r0, {cause}'),
            (False,f'ext {0xc8-cause}'),(False,'ld.b [%r0], %r0'),
            (True,'popn %r0'),(True,'reti')],'retained cause register or byte store '+n)
    require(instruction_owners(code,PREFIX+'KeyIRQ')==[
        (False,'pushn %r1'),(False,'ext 0'),(False,'ext 4106'),(False,'ld.w %r0, 7'),
        (True,'bset [%r0], 2'),(False,'ext 255'),(False,'ld.w %r1, 8'),
        (False,'ld.w %r0, 3'),(False,'ld.b [%r1], %r0'),
        (True,'popn %r1'),(True,'reti')],'key IRQ saved registers, cause address or store')


def delay_producer(code):
    # The assembler and compiler cooperate on the same two loops.
    # Use instruction indices so local label numbering can vary.
    for units in (4000,4):
        n=PREFIX+'Delay'+str(units)
        rows=instruction_owners(code,n)
        labels={}
        index=0
        for line in code.split('\n'+n+':',1)[1].splitlines():
            op=line.partition(';')[0].strip()
            if op.startswith('.size'):break
            if op.endswith(':'):
                require(op[:-1] not in labels,'duplicate delay label '+n)
                labels[op[:-1]]=index
            elif op:index+=1
        require(index==len(rows),'delay instruction count '+n)
        def edge(i,mnemonic,destination,manual=True):
            require(i<len(rows),'missing delay branch '+n)
            op,_,label=rows[i][1].partition(' ')
            require(op==mnemonic and labels.get(label)==destination,'delay branch target '+n)
            return (manual,op+' '+label)
        setup=[(False,'ext 62'),(False,'ld.w %r7, 31')] if units==4000 else []
        loop=5+len(setup)
        short=units==4
        bound='3' if short else '%r7'
        expected=[
            (True,'ld.uh %r6, %r6'),(False,'ld.w %r5, 0'),
            (True,'cmp %r5, %r6'),edge(3,'jruge.d',loop+11),(True,'ld.w %r4, 0'),
            *setup,
            (True,'nop'),(False,'add %r4, 1'),(True,'ld.uh %r4, %r4'),
            (short,'cmp %r4, '+bound),edge(loop+4,'jrule',loop,short),
            (False,'ld.w %r4, %r5'),(False,'add %r4, 1'),
            (True,'ld.uh %r5, %r4'),(True,'cmp %r5, %r6'),
            edge(loop+9,'jrult.d',loop),(True,'ld.w %r4, 0'),(False,'ret')]
        require(rows==expected,'delay counters, slots or timing '+n)
        require((len(rows)*2,sum(2 for inline,_ in rows if inline))==
                (REGIONS[n][2],REGIONS[n][4]),'delay byte ownership '+n)

def verify_wake_source(root,folder):
    import subprocess
    from link_c_module import config
    out=folder/'wake-reasons.s'
    subprocess.run([config.TOOLCHAIN/'clang.exe','--target=s1c33-none-elf','-Oz','-ffreestanding',
                    '-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding',
                    '-I',root,'-S',root/SOURCE,'-o',out],check=True)
    code=out.read_text()
    wake_producer(code)
    delay_producer(code)


def audit_stack(n,spec,root,folder,built,body,opcodes,targets):
    from c_type_introspection import parse_one
    from native_flow import Image
    a,z,size,frame,assembly,digest=REGIONS[n]
    require(active(spec)and targets[n]==a,'stack entry')
    folder.mkdir(parents=True,exist_ok=True)
    decl=parse_one(root/SOURCE,folder,False)
    row,=[r for r in decl['declarations']if r['name']==n and r['definition']]
    require(row['signature']=={'return':'void','parameters':[] if frame else ['unsigned int'],'variadic':False,'unspecified_parameters':False}
            and 'NakedAttr'not in row['attributes'] and not row['noreturn']and row['contains_inline_assembly'],'ABI '+n)
    require(sha((root/SOURCE).read_bytes().replace(b'\r\n',b'\n'))==SOURCE_HASH,'source pin')
    if n in {PREFIX+label for label in ('DefaultIRQ','WakeIRQ7','Reason4IRQ','KeyIRQ','Delay4000','Delay4')}:verify_wake_source(root,folder)
    block,records=inspect(built/'system-C.elf')
    require(block==inspect(built/'C/C-probe.elf')[0] and sha(body[0xe54:0xfd8])==COMPILED,'stack image')
    code=block[a-FIRST:a-FIRST+size]
    require(sha(code)==digest and code==body[a+OFFSET-0x2000000:a+OFFSET-0x2000000+size],'entry bytes')
    mem=Image(code,a,a,a+size,opcodes)
    rows=[];pc=a
    while pc<a+size:
        x=mem.decode(pc);rows.append(x);pc=x.end
    require(pc==a+size and all(x.base!='call'and (not x.relative or x.target in {ins.address for ins in rows})for x in rows),'outgoing transfer')
    stack=[x.word for x in rows if x.base in ('pushn','popn','reti','ret')]
    template={0:[0x640],4:[0x200,0x240,0x4c0],8:[0x201,0x241,0x4c0],64:[0x200,0x20e,0x24e,0x240,0x4c0]}
    require(stack==template[frame]and rows[-1].word==stack[-1] and all('%sp'not in x.text for x in rows),'stack operations')
    if frame:
        require([(x.address,x.target)for x in rows if x.relative]==([(0x1470,0x1504)] if frame==64 else []),'IRQ branch')
    return dict(no_known_vector=n==UNASSIGNED,machine_own_frame_max_bytes=frame,balanced_exit_paths=1,hardware_frame_bytes=8 if frame else 0,
                CPU_assembly_bytes=assembly,exact_CPU_instruction_template_verified=True,CPU_assembly_only_no_C_body=False,
                kind='iram_'+n[len(PREFIX):],fixed_IRAM_wake=next(x for x in records if x['name']==n))
