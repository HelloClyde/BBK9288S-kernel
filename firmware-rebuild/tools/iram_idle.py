"""C33 internal-RAM idle leaf. The image owns the load bytes, not a jump.

Both the C prelink and the full ELF must have one real 96-byte function at
VMA 0x14, LMA 0x2001b9c. The factory reset copy loads exactly these bytes.
Neither the mutable word below the entry nor the rotation service can move.
"""
from pathlib import Path
import hashlib,json,re,struct
from native_flow import Image
import iram_rotation as rotation
NAME='native_input_EnterIdleHalt2'
SECTION='.c_'+NAME
VMA,LMA,SIZE=0x14,0x2001b9c,96
PRE=0x2001b98
POST=0x2001ce6
PROFILE=dict(name=NAME,start=hex(LMA),end=hex(LMA+SIZE),source='input_iram_idle.c',
             fixed_iram_entry=hex(VMA),C_entry_type='void (void)',C_entry_return_type='void')
PROFILE['return']='void'
CALLERS={'native_system_IdleTask':0x20084f8,'native_input_ServiceCalibrationEvents':0x2008946}
ORIGINAL='3afd214fd63ea6f1be73f3a33a4d9afdd0fb0429f25fb8fad848875a2af48383'
COMPILED='40e157820da1e6fd02e114385bb1bd6b3a79f14fbe771457bb5cc19486505513'
def sha(blob):return hashlib.sha256(blob).hexdigest()
def require(test,message):
    if not test:raise ValueError('IRAM idle: '+message)

COUNTER='native_boot_idle_counter'

def compile_options(source):
    # Never change the addressing ABI for any other translation unit.
    if Path(source).name != PROFILE['source']:return ()
    return ('-Xclang','-target-feature','-Xclang','+r8-abs')

def check_counter(elf):
    """Validate both IRAM addressing and read-only template ownership.

    R8 is a caller-saved register. The address base must be established
    locally at 0x22, after the status write and before any absolute access.
    Pinned whole-leaf bytes also exclude intervening clobbers and branches.
    """
    data=Path(elf).read_bytes()
    require(data[:6]==b'\x7fELF\x01\x01','counter ELF')
    po,so=struct.unpack_from('<II',data,28)
    ps,pn,ss,sn,st=struct.unpack_from('<5H',data,42)
    require(ps==32 and ss==40,'counter ELF table sizes')
    secs=[struct.unpack_from('<10I',data,so+i*ss) for i in range(sn)]
    def name(table,off):
        start=secs[table][4]+off
        return data[start:data.index(0,start)]
    def named(n):
        match=[i for i,s in enumerate(secs) if name(st,s[0])==n]
        require(len(match)==1,'counter section '+repr(n))
        return match[0]
    owner=named(b'.idle_initial')
    slot=secs[owner];off=slot[4]
    require(slot[1:4]==(1,2,0x10) and slot[5]==4 and data[off:off+4]==bytes(4),
            'counter template')
    loads=[]
    for i in range(pn):
        typ,ptr,v,l,size,mem,flags,align=struct.unpack_from('<8I',data,po+i*ps)
        if typ==1 and ptr<=off and off+4<=ptr+size:
            loads.append((flags,v+off-ptr,l+off-ptr))
    require(loads==[(4,0x10,PRE)],'counter load or execution address')
    tab=named(b'.symtab');sy=secs[tab]
    require(sy[1]==2 and sy[9]==16 and not sy[5]%16,'counter symbol table')
    wanted={COUNTER.encode():(0x10,0,16,0,owner), b'native_idle_initial':(0x10,4,17,0,owner)}
    found={}
    for i,at in enumerate(range(sy[4],sy[4]+sy[5],16)):
        key,*entry=struct.unpack_from('<IIIBBH',data,at)
        n=name(sy[6],key)
        if n in wanted:
            require(n not in found and tuple(entry)==wanted[n],'counter symbol '+repr(n))
            found[n]=i
    require(found.keys()==wanted.keys(),'counter symbols')
    idx=found[COUNTER.encode()]
    index=named(SECTION.encode());low=secs[index]
    code=data[low[4]:low[4]+low[5]]
    require(low[1:4]==(1,6,VMA) and low[5]==SIZE and sha(code)==COMPILED,
            'counter uses unqualified executable')
    require(struct.unpack_from('<H',code,0x22-VMA)==(0x6c08,),'R8 zero must be local')
    accesses=((0x24,0x3c88),(0x3c,0x308d),(0x54,0x3c8d))
    for pc,op in accesses:
        require(struct.unpack_from('<3H',code,pc-VMA)==(0xc000,0xc010,op),
                'counter addressing, width or direction')
    refs=[q for q in secs if q[1] in (4,9) and q[7]==index]
    require(len(refs)==1 and refs[0][1]==4 and refs[0][6]==tab and refs[0][5]==72 and
            refs[0][9]==12,'counter relocation table')
    r=refs[0]
    actual=list(struct.iter_unpack('<IIi',data[r[4]:r[4]+r[5]]))
    require(actual==[(pc+2*i,(idx<<8)|(10+i),0) for pc,_ in accesses for i in range(2)],
            'idle requires only three R8 absolute word references')
    return dict(name=COUNTER,template='native_idle_initial',section='.idle_initial',
                VMA='0x10',LMA=hex(PRE),local_zero='0x22',
                accesses=[hex(pc) for pc,_ in accesses],pairs=3)

def active(spec):
    rows=[f for f in spec['functions'] if f['name']==NAME or 'fixed_iram_entry'in f]
    if not rows:return False
    require(rows==[PROFILE],'noncanonical or duplicate fixed IRAM entry')
    for table in ('imports','bindings'):
        require(NAME not in spec[table],'function must be defined by ELF, not a linker alias')
        for value in spec[table].values():
            if not value.startswith('0x'):continue
            addr=int(value,16)
            require(not(VMA<=addr<VMA+SIZE or LMA<=addr<LMA+SIZE),'unqualified binding into IRAM leaf')
    require(set(CALLERS)|{'native_system_ResetEntry','native_system_CopyBootstrap'}<={f['name']for f in spec['functions']},
            'both direct callers and bootstrap providers required')
    return rotation.active(spec)

def cut_assembly(text):
    marker=lambda at: list(re.finditer(r'^ [^\n]+ ; '+format(at,'08x')+r' ',text,re.M))
    left,=marker(LMA);right,=marker(LMA+SIZE)
    first,last=left.start(),right.start()
    gap=text[first:last]
    require('.section' not in gap and len(gap.splitlines())==48,'native slot must have exactly 48 words')
    require('02001b9a nop'in text[:first].splitlines()[-1] and gap.splitlines()[-1].endswith('02001bfa ret'),
            'misaligned boot copy cut')
    return text[:first]+'.section .native_after_idle,"ax",@progbits\n'+rotation.trim(text[last:])

def layout(text,whole):
    # Place this low-VMA section last, so ld.lld never propagates the
    # nonzero load delta into neighboring ordinary firmware sections.
    if whole:
        anchor=' .recovered_0000 : { *(.recovered_0000) }'
        require(text.count(anchor)==1,'missing unclassified boot owner')
        text=text.replace(anchor,anchor+'''
 ASSERT(. == 0x2001b9c, "misplaced IRAM copy start")
 . = 0x2001cd6;
 .native_after_idle : { *(.native_after_idle) }
 ASSERT(. == 0x2004794, "misplaced boot tail")''')
    marker=' /DISCARD/ :'
    require(text.count(marker)==1 and SECTION not in text and NAME+' ='not in text,'unexpected duplicate linker symbol')
    rule=f''' {SECTION} 0x14 : AT(0x2001b9c) {{ KEEP(*({SECTION})) }}
 ASSERT(LOADADDR({SECTION}) == 0x2001b9c, "wrong idle load address")
 ASSERT(SIZEOF({SECTION}) == 96, "IRAM must fit exactly below rotation")
 ASSERT({NAME} == 0x14, "wrong idle entry or duplicate symbol")
'''
    return rotation.layout(text.replace(marker,rule+marker))

def inspect(elf,relocations=None):
    path=Path(elf);data=path.read_bytes()
    require(data[:6]==b'\x7fELF\x01\x01','requires a little-endian ELF32 image')
    po,so=struct.unpack_from('<II',data,28)
    ps,pn,ss,sn,st=struct.unpack_from('<5H',data,42)
    sections=[struct.unpack_from('<10I',data,so+i*ss)for i in range(sn)]
    segments=[struct.unpack_from('<8I',data,po+i*ps)for i in range(pn)]
    def readname(table,at):
        start=sections[table][4]+at
        return data[start:data.index(0,start)].decode()
    matches=[(i,s)for i,s in enumerate(sections)if readname(st,s[0])==SECTION]
    require(len(matches)==1,'missing or duplicated low address section')
    index,sec=matches[0]
    require(sec[1:4]==(1,6,VMA)and sec[5]==SIZE,'section type, flags, VMA or size')
    slot=sec[4]
    loads=[r for r in segments if r[0]==1 and r[1]<=slot and slot+SIZE<=r[1]+r[4]]
    require(len(loads)==1,'must be covered by a unique PT_LOAD segment')
    load=loads[0]
    require(load[2]+slot-load[1]==VMA and load[3]+slot-load[1]==LMA and load[6]==5,'incorrect load/file mapping')
    code=data[slot:slot+SIZE]
    require(sha(code)==COMPILED,'pinned C leaf code changed; requalify HALT and timing')
    counter=check_counter(elf)
    funcs={};idle=[]
    for tab in sections:
        if tab[1]!=2:continue
        for p in range(tab[4],tab[4]+tab[5],tab[9]):
            k,at,length,info,other,idx=struct.unpack_from('<IIIBBH',data,p)
            n=readname(tab[6],k)
            if n==NAME:idle.append((at,length,info,idx))
            if info==18 and idx<sn and idx:
                sy=sections[idx]
                funcs[n]=(at,length,sy[4]+at-sy[3])
                if n!=NAME:require(not(VMA<=at<VMA+SIZE or LMA<=at<LMA+SIZE),'unexpected alias into service')
    require(idle==[(VMA,SIZE,18,index)],'requires section-defined global STT_FUNC, never SHN_ABS')
    sites=[]
    if relocations is None:relocations=json.loads(path.with_suffix('.relocations.json').read_bytes())['records']
    edges=[r for r in relocations if r['symbol']==NAME]
    require(len(edges)==2,'expected exactly two C callers')
    from native_flow import displacement
    for n in CALLERS:
        at,length,ptr=funcs[n]
        candidates=[r for r in edges if at<=int(r['address'],16)<at+length]
        require(len(candidates)==1,'missing/misdirected C CALL from '+n)
        row=candidates[0];pc=int(row['address'],16)
        require(int(row['symbol_target'],16)==int(row['corrected_target'],16)==VMA,'wrong relocation target')
        hi,mid,op=struct.unpack_from('<HHH',data,ptr+pc-at)
        require(hi&0xe000==mid&0xe000==0xc000 and op&0xff00==0x1c00 and
                pc+4+displacement(op,(hi&8191,mid&8191))==VMA,'actual ELF CALL does not reach 0x14')
        sites.append(dict(caller=n,address=hex(pc),target=hex(VMA)))
    return code,dict(low_rotation=rotation.inspect(elf,relocations)[1],symbol=NAME,VMA=hex(VMA),LMA=hex(LMA),size=SIZE,sha256=COMPILED,
                     counter=counter,global_section_defined_function=True,actual_linked_calls=sites)

def verify_image(elf,probe,stock,rebuilt,expected,opcodes,relocations):
    code,proof=inspect(elf,relocations)
    require(code==inspect(probe)[0],'prelink and full link idle bytes differ')
    first=PRE-0x2000000;last=POST-0x2000000
    old=stock[first:last]
    require(len(old)==334 and sha(old)==ORIGINAL,'unqualified source image')
    require(expected[first:last]==old,'unexpected bootstrap edits outside the linker section')
    require(stock.find(struct.pack('<I',LMA))<0,'unclassified absolute ROM pointer to idle entry')
    expected[first+4:first+100]=code
    proof['low_rotation']=rotation.verify_image(elf,probe,stock,expected,rebuilt)
    require(rebuilt[first:last]==expected[first:last],'counter word, C leaf or neighboring rotation payload changed')
    main=Image(rebuilt,0x2000000,0x2000000,0x2000000+len(rebuilt),opcodes)
    source=Image(stock,0x2000000,0x2000000,0x2000000+len(stock),opcodes)
    for address in CALLERS.values():
        a=source.decode(address);b=main.decode(address)
        require(a.relative and a.base=='call'and not a.delayed and a.target==VMA and
                (a.word,a.ext)==(b.word,b.ext)and b.target==VMA,'legacy relative CALL changed')
    for row in proof['actual_linked_calls']:
        x=main.decode(int(row['address'],16))
        require(x.relative and x.base=='call'and x.target==VMA,'image call differs from ELF')
    proof.update(full_copy_sha256=sha(rebuilt[first:last]),source_copy_sha256=ORIGINAL,
        boot_block=[hex(PRE),hex(POST)],counter_word='0x10',rotation_entry='0x74',legacy_sites=[hex(i)for i in CALLERS.values()])
    return proof

def audit_stack(spec,root,folder,built,body,opcodes,targets):
    from c_type_introspection import parse_one
    from audit_c_stack import own_frame
    require(active(spec)and targets[NAME]==VMA,'stack audit entry')
    folder.mkdir(parents=True,exist_ok=True)
    decl=parse_one(root/PROFILE['source'],folder,False)
    selected=[r for r in decl['declarations']if r['name']==NAME and r['definition']]
    require(len(selected)==1 and selected[0]['signature']=={'return':'void','parameters':[],'variadic':False,'unspecified_parameters':False}
            and 'NakedAttr' not in selected[0]['attributes'] and not selected[0]['noreturn'],'incorrect C ABI')
    code,proof=inspect(built/'system-C.elf')
    require(code==inspect(built/'C/C-probe.elf')[0]==body[LMA-0x2000000:LMA-0x2000000+SIZE],'stack audit ELF/image mismatch')
    mem=Image(code,VMA,VMA,VMA+SIZE,opcodes)
    seq=mem.trace(VMA)
    require(not seq['calls']and not seq['unresolved']and not seq['external_transfers']and len(seq['instructions'])==33,'external dependency')
    require(all('%sp'not in x.text and x.base not in ('pushn','popn')for x in seq['instructions'].values()),'non-leaf stack use')
    require([mem.decode(p).base for p in range(0x64,0x74,2)]==['ld.b','sub','bset','halt','nop','nop','nop','ret'],'CPU suspend sequence')
    row=own_frame(mem,VMA,VMA+SIZE)
    require(row['machine_own_frame_max_bytes']==0 and row['balanced_exit_paths']==1,'IRAM stack contract')
    row.update(fixed_IRAM=proof,CPU_halt='0x6a',resume='0x6c',post_wake_NOPS=3,
               no_external_memory_during_sleep=True,return_PC_read_only_after_wake=True)
    return row

def split_probe(binary,payload,origin):
    # Objcopy orders flat bytes by load address. Keep the ELF (including
    # the linked references to its low section) intact and require a fully
    # empty gap before exposing the ordinary C module at its prior origin.
    full=binary.read_bytes()
    low,_=rotation.inspect(binary.with_suffix('.elf'))
    require(full[SIZE:SIZE+len(low)]==low,'rotation prelink gap')
    binary.with_name('C-rotation.bin').write_bytes(low)
    full=full[:SIZE]+bytes(len(low))+full[SIZE+len(low):]
    split=origin-LMA
    require(len(full)>split>SIZE and full[:SIZE]==payload and not any(full[SIZE:split]),
            'unexpected prelink load ranges')
    binary.write_bytes(full[split:])
