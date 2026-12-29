"""Pin five early fixed ROM functions. No known in-kernel caller.
CPU timing loops and atomic bit operations remain distinct from the C logic.
Isolated register traces are not evidence of a real bootloader call or cycle accuracy.
"""
from pathlib import Path
import hashlib,struct
from native_flow import Image
BASE=0x2000000
FIRST,LAST=BASE+0xbfc,BASE+0xe54
SOURCE='prefix_power.c'
def sha(x):return hashlib.sha256(x).hexdigest()
def require(ok,why):
    if not ok:raise ValueError('prefix hardware: '+why)
ORIGINAL='21dc72ffb3f4c7496c513a8f845f329871290f93de08f5b6a10bb1d9eecbda01'
SOURCE_HASH='de34f40456d3c9d49cda9d49b449d4b89e4f20c5326001691f36ea7202e9ae6a'
REGIONS={
    'native_prefix_SetBusControl':(0x2000bfc,0x2000c74,106,0,(),'c57d628890a8e69b6e91278e17ddfad36d946b8bb7db7c489c7a0cd271656c5d'),
    'native_prefix_SetClockPair':(0x2000c74,0x2000cdc,74,1,((33557680, 132),),'df4fdb58ab9b138c2a33664d95396b1a026aabddf1ad3128a0a5100c2f13645b'),
    'native_prefix_SetRailPair':(0x2000cdc,0x2000d32,86,1,((33557750, 99999),),'09ec743f90d6c6ad4a76eaa8c59f52c597da8a6f63a95d8f1c13df58527817b5'),
    'native_prefix_StartMemory':(0x2000d32,0x2000dfc,166,0,((33557878, 999), (33557928, 1), (33557952, 1), (33557962, 1)),'680cf259aa29996978ed75f27f1cafae27e2c0943b30717586371212e1fc1eb8'),
    'native_prefix_FinishBus':(0x2000dfc,0x2000e54,80,1,(),'cd2b99b00fd39f12563bda779c84ed8fc96d0e6326b62dde23ea879b64dfaa23'),
}
PROFILE=[]
for n,(a,z,size,argc,loops,digest)in REGIONS.items():
    row=dict(name=n,start=hex(a),end=hex(z),source=SOURCE,fixed_prefix_entry=hex(a),
             no_known_kernel_caller=True,C_entry_type='void (unsigned int)' if argc else 'void (void)',
             C_entry_return_type='void')
    row['return']='void'
    if loops:row['cpu_boundary']=dict(kind='prefix_timing_'+n[len('native_prefix_'):])
    PROFILE.append(row)
def active(spec):
    rows=[x for x in spec['functions']if x['name']in REGIONS or 'fixed_prefix_entry'in x]
    if not rows:return False
    require(rows==PROFILE and sum('fixed_wake_entry'in f for f in spec['functions'])==7,'unexpected profile')
    require(not any(f not in rows and int(f['start'],0)<LAST and int(f['end'],0)>FIRST for f in spec['functions']),'overlap')
    for group in ('bindings','imports'):
        for n,v in spec[group].items():
            require(n not in REGIONS and v not in REGIONS and not(v.startswith('0x')and FIRST<=int(v,0)<LAST),'binding')
    return True
def cut(text):
    marker='.incbin "original-body.bin", 3024, 644\n'
    require(text.count(marker)==1 and text.endswith(marker),'prefix_tail split')
    return text.replace(marker,'.incbin "original-body.bin", 3024, 44\n')
def layout(text,whole):
    if whole:
        anchor=' .native_prefix_tail : { *(.native_prefix_tail) }'
        require(text.count(anchor)==1,'missing prefix tail')
        text=text.replace(anchor,anchor+'\n ASSERT(. == 0x2000bfc, "fixed ROM entry start")\n . = 0x2000e54;')
    anchor=' /DISCARD/ :'
    require(text.count(anchor)==1,'missing linker end')
    for n,(a,z,size,*_)in REGIONS.items():
        sec='.c_'+n
        require(sec not in text and n+' ='not in text,'duplicate provider')
        text=text.replace(anchor,f''' {sec} {a:#x} : AT({a:#x}) {{ KEEP(*({sec})) }}
 ASSERT({n}=={a:#x}, "fixed address")
 ASSERT(LOADADDR({sec})=={a:#x}, "must execute in place")
 ASSERT(SIZEOF({sec})=={size}, "fixed size")
'''+anchor)
    return text
def inspect(elf):
    data=Path(elf).read_bytes()
    require(data[:6]==b'\x7fELF\x01\x01','ELF32 required')
    po,so=struct.unpack_from('<II',data,28)
    ps,pn,ss,sn,st=struct.unpack_from('<5H',data,42)
    secs=[struct.unpack_from('<10I',data,so+i*ss)for i in range(sn)]
    segs=[struct.unpack_from('<8I',data,po+i*ps)for i in range(pn)]
    def name(table,at):
        first=secs[table][4]+at
        return data[first:data.index(0,first)].decode()
    block=bytearray(LAST-FIRST)
    seen=set();expected={};indices=set();records=[]
    for n,(a,z,size,argc,loops,digest) in REGIONS.items():
        (i,s),=[(j,r)for j,r in enumerate(secs)if name(st,r[0])=='.c_'+n]
        require(s[1:4]==(1,6,a)and s[5]==size<=z-a,'code section '+n)
        off=s[4]
        seg,=[r for r in segs if r[0]==1 and r[1]<=off and off+size<=r[1]+r[4]]
        require(seg[2]==seg[3] and seg[3]+off-seg[1]==a and seg[6]==5,'load mapping '+n)
        code=data[off:off+size]
        require(sha(code)==digest,'instruction hash '+n)
        block[a-FIRST:a-FIRST+size]=code
        expected[n]=(a,size,18,i);indices.add(i)
        records.append(dict(name=n,entry=hex(a),limit=hex(z),code_bytes=size,padding=z-a-size,
            sha256=digest,argument='unsigned int, low byte'if argc else 'void',
            timing_loops=[dict(branch=hex(pc),limit=limit)for pc,limit in loops],known_kernel_caller=False))
    for i,s in enumerate(secs):
        if s[2]&2 and s[3]<LAST and s[3]+s[5]>FIRST and s[5]:require(i in indices,'overlapping section')
        if s[1]in (4,9):require(s[7]not in indices,'unexpected reference from fixed code')
        if s[1]!=2:continue
        for p in range(s[4],s[4]+s[5],s[9]):
            k,at,length,info,other,idx=struct.unpack_from('<IIIBBH',data,p)
            n=name(s[6],k)
            if n in expected:
                require(n not in seen and (at,length,info,idx)==expected[n],'genuine STT_FUNC '+n)
                seen.add(n)
            elif info&15!=3:require(idx not in indices and not FIRST<=at<LAST,'alias '+n)
    require(seen==expected.keys(),'missing function')
    return bytes(block),records
def split(binary):
    raw,records=inspect(binary.with_suffix('.elf'))
    data=binary.read_bytes()
    require(data.startswith(raw)and len(data)>len(raw),'prelink prefix')
    binary.write_bytes(data[len(raw):])
    return records
def types(root,folder):
    from c_type_introspection import parse_one
    folder.mkdir(parents=True,exist_ok=True)
    source=root/SOURCE
    require(sha(source.read_bytes().replace(b'\r\n',b'\n'))==SOURCE_HASH,'source pin')
    ast=parse_one(source,folder,False)
    proofs={}
    for n,(a,z,size,argc,loops,digest) in REGIONS.items():
        row,=[x for x in ast['declarations']if x['name']==n and x['definition']]
        signature=dict(parameters=['unsigned int']if argc else [],variadic=False,unspecified_parameters=False)
        signature['return']='void'
        require(row['signature']==signature and not row['noreturn']and 'NakedAttr'not in row['attributes'],'ABI '+n)
        proofs[n]=signature
    return proofs
def fixed_code(block,n,opcodes):
    a,z,size,argc,loops,digest=REGIONS[n]
    code=block[a-FIRST:a-FIRST+size]
    require(sha(code)==digest,'code mismatch')
    mem=Image(code,a,a,a+size,opcodes)
    rows=[];pc=a
    while pc<a+size:
        i=mem.decode(pc);rows.append(i);pc=i.end
    require(pc==a+size and rows[-1].word==0x640,'ROM return')
    starts={x.address for x in rows}
    require(all(x.base not in ('call','reti','pushn','popn')and(not x.relative or x.target in starts)and '%sp'not in x.text for x in rows),'non-local transfer')
    require([x.address for x in rows if x.base=='jrle'and x.delayed]==[p for p,_ in loops],'timer branch')
    for p,_ in loops:
        before=mem.decode(p-2);branch=mem.decode(p);after=mem.decode(p+2)
        require(before.base=='cmp'and branch.word==0xfff and branch.target==p-2 and after.word==0x6010|(before.word&15),'delay slot')
    return mem,dict(timed_CPU_instructions=3*len(loops),timing_assembly_bytes=6*len(loops),
                    atomic_bit_operations=sum(x.base in ('bset','bclr')for x in rows),
                    no_outgoing_calls=True,inside_local_branches_only=True)
def verify(elf,probe,stock,rebuilt,expected,opcodes,relocations,root,folder):
    block,records=inspect(elf)
    require((block,records)==inspect(probe),'prelink mismatch')
    a,z=FIRST-BASE,LAST-BASE
    require(sha(stock[a:z])==ORIGINAL and stock[a:z]==expected[a:z] and rebuilt[a:z]==block,'image mismatch')
    require(not any(FIRST<=int(r[k],16)<LAST for r in relocations for k in ('address','corrected_target')),'linked transfer')
    require(not any(struct.pack('<I',i)in stock for i in REGIONS_ADDRESSES),'unexpected literal entry')
    refs=[]
    memory=Image(stock,BASE,0x2000e54,0x2099016,opcodes)
    pc=memory.start
    while pc<memory.end:
        x=memory.decode(pc);pc=x.end
        if x.relative and FIRST<=x.target<LAST:refs.append(x.address)
        if x.word&0xfc00==0x6c00 or x.word&0xfff0==0x22f0:
            r={15:0};memory.constant_step(x,r)
            if FIRST<=(r.get(x.word&15)or 0)<LAST:refs.append(x.address)
        if len(x.ext)==2 and FIRST<=((x.ext[0]<<13)|x.ext[1])<LAST:refs.append(x.address)
    require(not refs,'unexpected known caller')
    expected[a:z]=block
    for r in records:r.update(fixed_code(block,r['name'],opcodes)[1])
    return dict(entries=records,types=types(root,folder),original_sha256=ORIGINAL,compiled_sha256=sha(block),
                bytes=600,ordinary_C=2,CPU_timing_boundaries=3,external_calls=0,
                scope='No known immediate or relative kernel references. External entry, runtime constructed pointers, real peripheral effects and clock timings remain unverified.')
REGIONS_ADDRESSES=tuple(r[0]for r in REGIONS.values())
def audit_stack(n,spec,root,folder,built,body,opcodes,targets):
    from audit_c_stack import own_frame
    a,z,size,argc,loops,digest=REGIONS[n]
    require(active(spec)and targets[n]==a,'stack entry')
    block,records=inspect(built/'system-C.elf')
    require(block==inspect(built/'C/C-probe.elf')[0]==body[FIRST-BASE:LAST-BASE],'stack image')
    mem,details=fixed_code(block,n,opcodes)
    row=own_frame(mem,a,a+size)
    require(row['machine_own_frame_max_bytes']==0 and row['balanced_exit_paths']==1,'stack frame')
    row.update(details,fixed_ROM_prefix=next(r for r in records if r['name']==n),verified_C_type=types(root,folder)[n])
    if loops:
        row.update(kind='prefix_timing_'+n[len('native_prefix_'):],CPU_assembly_bytes=details['timing_assembly_bytes']+2*details['atomic_bit_operations'],
                   CPU_assembly_only_no_C_body=False,exact_CPU_instruction_template_verified=True)
    return row
