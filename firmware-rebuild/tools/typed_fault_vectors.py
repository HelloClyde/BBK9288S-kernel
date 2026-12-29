"""Stock exception table and exact save/switch/BRK boundaries."""
from pathlib import Path
import hashlib,struct,re,subprocess
from native_flow import Image,encoded_branch
from c_type_introspection import parse_one
from link_c_module import config
SOURCE='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
BODY='native_fault_Display'
PROVIDER={'name':BODY,'start':'0x2066682','end':'0x2066748','source':'fault_display.c','return':'void'}
DEFAULT='native_fault_DefaultEntry'
BUS='native_fault_BusErrorEntry'
DIVZERO='native_fault_DivZeroEntry'
REASON1='native_fault_Reason1Entry'
CAT={
 REASON1:(0x200470e,1,'bb7bf081e1e344b2eab074208ef23d501ca8759f130ca8c0dd0a42d8d05ab7f6'),
 DEFAULT:(0x20046f0,0,'0ee9aa1aac39ecb45f8f396c015d933b5f98da767dc8636896eb6cb02895bea0'),
 BUS:(0x200472c,3,'9683ea653f1151983d042ca10f1ae49ff7238a0552df68cc2c4316b670a403e7'),
 DIVZERO:(0x200474a,4,'6a206524686f9355d614b121cffb6b25e3c0d58fe8485b6e229c1cb692d31fc1')}
DEFAULTS=(7,8,12,13,14,15,16,17,18,21,22,23,24,26,31,32,33,34,35,39,43,44,45,47,
          51,52,54,55,59,60,61,62,63,64,66,67,*range(71,90),*range(91,115))
VECTORS={4:DIVZERO,6:BUS,**{i:DEFAULT for i in DEFAULTS}}
KINDS={name:'fault_'+name.split('_')[-1]for name in CAT}
def sha(data):return hashlib.sha256(data).hexdigest()
def require(flag,message):
    if not flag:raise ValueError('fault entry '+message)
def provider(n):
    a=CAT[n][0]
    return {'name':n,'start':hex(a),'end':hex(a+30),'source':'fault_entries.c','return':'context_transfer',
            'cpu_boundary':dict(kind=KINDS[n],body_provider=BODY)}
def selectors():
    return [dict(address=hex(0x2000000+4*v),provider=n,original_target=hex(CAT[n][0]),kind=KINDS[n])
            for v,n in sorted(VECTORS.items())]
def decode_frame(memory,at,target,reason,native=False):
    seq=[]
    # Stock CALL.d passes the reason in its delay slot. C33 clang emits
    # a normal CALL immediately after loading the first argument. Both
    # leave the same return PC at BRK on the emergency stack.
    arg=(0x6c06|(reason<<4),())
    callsite=(None,arg) if native else (arg,None)
    for pair in ((0x20f,()),(0xa420,()),(0xa431,()),(0x201,()),(0xa417,()),
                 (0x6c00,(72,0)),(0xa001,()),*callsite,(0x400,()),(0x640,())):
        i=memory.decode(at)
        if pair is None:
            require(i.base=='call' and i.delayed==native and i.relative and len(i.ext)==2 and i.target==target,'display CALL')
            if native:
                words=encoded_branch(0x1d00,(0,0),i.pc,target)
                require([0xc000|e for e in i.ext]+[i.word]==words,'stock delayed CALL encoding')
            else:
                from typed_timer_vectors import call
                call(i,target)
        else:require((i.word,i.ext)==pair,'CPU instruction '+hex(at))
        seq.append(dict(address=hex(at),instruction=i.text,EXT=list(i.ext)))
        at=i.end
    return seq,at
def frame(memory,entry,end,kind,body,targets):
    found=[n for n in CAT if KINDS[n]==kind]
    require(len(found)==1 and targets.get(found[0])==entry and targets.get(BODY)==body and body!=entry,'provider identity')
    reason=CAT[found[0]][1]
    seq,last=decode_frame(memory,entry,body,reason)
    require(last==end==entry+30,'entry size')
    return dict(kind=kind,CPU_assembly_bytes=18,C_fault_entry_bytes=12,C_body=hex(body),instructions=seq,
        exact_CPU_instruction_template_verified=True,business_logic_in_boundary=False,
        machine_own_frame_max_bytes=72,balanced_exit_paths=0,stack_operations=[],
        RETI_restores_saved_PSR_and_caller_PC=False,no_return_to_old_stack=True,
        context_frame_contract=dict(reason=reason,hardware_PSR_PC_bytes=8,saved_registers='ALR,AHR,R0..R15',
            saved_frame_offset_from_pre_exception_SP=-80,PSR_offset=72,PC_offset=76,
            R7_points_to_original_frame=True,emergency_SP='0x2400000',C_body_return_PC_bytes=4,
            terminal='BRK with original trailing RET, no POPN or RETI'))
def validate_slots(body,base,spec,memory):
    selected=[f for f in spec['functions'] if f['name']in CAT or f.get('cpu_boundary',{}).get('kind')in KINDS.values() or
              any(int(f['start'],0)<at+30 and int(f['end'],0)>at for at,_,_ in CAT.values())]
    requested=spec.get('ROM_fault_vector_slots',[])
    if not selected and not requested:return {}
    require(spec['source_sha256']==SOURCE and base==0x2000000 and memory is not None and
            memory.base==base and memory.body==body,'original source')
    require(len(selected)==4 and all(selected.count(provider(n))==1 for n in CAT),'complete provider set')
    require([f for f in spec['functions']if f['name']==BODY]==[PROVIDER]and
            not ({BODY,*CAT}&set(spec['imports'])),'shared C provider')
    require(len(DEFAULTS)==79 and len(VECTORS)==81 and sorted(requested,key=lambda r:r['address'])==selectors(),'selector inventory')
    for n,(at,reason,digest)in CAT.items():
        require(sha(body[at-base:at-base+30])==digest,'original frame digest')
        flow=memory.trace(at)
        require(len(flow['instructions'])==11 and not flow['unresolved']and not flow['external_transfers']and
                set(flow['calls'])=={0x2066682},'original frame flow')
        _,end=decode_frame(memory,at,0x2066682,reason,True)
        require(end==at+30,'native extent')
        actual=[i for i in range(128)if memory.read32(base+4*i)==at]
        if n==REASON1:
            require(not actual and n not in VECTORS.values(),'dormant entry acquired a vector')
        require(actual==sorted(i for i,k in VECTORS.items()if k==n)and body.count(struct.pack('<I',at))==len(actual),'aliases')
    require(body[0x21dd84:0x21dd9c]==b'PSR=%8X\0PC =%8X\0SP =%8X\0','integer formats')
    digest=sha(Path(__file__).read_bytes())
    return {base+v*4:dict(original_target=hex(CAT[n][0]),table_kind=KINDS[n],interrupt_provider=n,body_provider=BODY,
          vector_number=v,hardware_role=n,native_entry_sha256=CAT[n][2],catalog_sha256=digest,
          evidence='typed_fault_vectors.py CAT',ordinary_CALL_ABI=False,fault_irq=True)for v,n in sorted(VECTORS.items())}
def validate_types(slots,src,out,include_dirs=()):
    out=Path(out);out.mkdir(exist_ok=True,parents=True)
    entries=parse_one((Path(src)/'fault_entries.c').resolve(),out,False,include_dirs=include_dirs)
    display=parse_one((Path(src)/'fault_display.c').resolve(),out,False,include_dirs=include_dirs)
    require(sha((Path(src)/'fault_display.c').read_text(encoding='utf-8').encode())=='17e061960a1e873f00d4b4f9c607dc392d25a8783a9187835e6b87c9da2ced82','frame consumer')
    require(sha((Path(src)/'native_fault_frame.h').read_text(encoding='utf-8').encode())=='c1c5363464436878ab2ac95819902629755382c14f4691fd1275e3132f22ea9d','interrupted register file')
    for n,ast,definition in [(k,entries,True) for k in CAT]+[(BODY,entries,False),(BODY,display,True)]:
        found=[d for d in ast['declarations']if d['name']==n and d['definition']==definition]
        sig={'return':'void','parameters':[] if n!=BODY else ['unsigned int','const volatile struct NativeFaultFrame *'],'variadic':False,'unspecified_parameters':False}
        require(len(found)==1 and found[0]['signature']==sig and not found[0]['noreturn'],'actual type '+n)
        require('NakedAttr' not in found[0]['attributes'] and found[0]['contains_inline_assembly']==(n!=BODY),'CPU boundary '+n)
        if n!=BODY:
            require(found[0]['attributes']==['NoInlineAttr','SectionAttr','UsedAttr'],'compiler entry '+n)
            refs=[r for r in ast['function_references'] if r['caller']==n]
            require([(r['callee'],r['visible_type']) for r in refs]==[
                ('__builtin_stack_address','void *(void)'),
                (BODY,'void (unsigned int, const volatile struct NativeFaultFrame *)')],
                'stack capture then display '+n)
    verify_producers(src,out,include_dirs)
    return [dict(interrupt_provider=r['interrupt_provider'],body_provider=BODY,vector_number=r['vector_number'],
            source_sha256=entries['source_sha256'],body_sha256=display['source_sha256'],ordinary_CALL_ABI=False)for r in slots.values()]
def validate_module(slots,directory,module,opcodes):
    directory=Path(directory);raw=(directory/'C-probe.bin').read_bytes();base=int(module['address'],16)
    require(sha(raw)==module['sha256'],'module hash')
    image=Image(raw,base,base,base+len(raw),opcodes)
    syms={n:int(v,16)for n,v in module['symbols'].items()}
    sections={}
    dump=subprocess.check_output([config.TOOLCHAIN/'llvm-readelf.exe','--sections','--wide',directory/'C-probe.elf'],text=True)
    for line in dump.splitlines():
        z=re.match(r'\s*\[\s*\d+\]\s+(\S+)\s+PROGBITS\s+([0-9a-fA-F]+)\s+\S+\s+([0-9a-fA-F]+)',line)
        if z:sections[z[1]]=(int(z[2],16),int(z[3],16))
    target=syms[BODY]
    require(image.inside(target) and sections['.c_'+BODY][0]==target and int(module['C_bodies'][BODY],16)==target,'display address')
    frames={}
    for n in CAT:
        entry=syms[n]
        require(image.inside(entry) and sections['.c_'+n]==(entry,30),'entry section')
        frames[n]=frame(image,entry,entry+30,KINDS[n],target,syms)
    return [dict(interrupt_provider=r['interrupt_provider'],body_provider=BODY,vector_number=r['vector_number'],
          module_sha256=module['sha256'],**frames[r['interrupt_provider']])for r in slots.values()]

def emitted(code):
    # Distinguish the compiler-provided R7 capture and C call from the
    # hand-written bank save, physical SP switch and terminal trap.
    for n,(_,reason,_) in CAT.items():
        require(code.count('\n'+n+':')==1,'emitted name '+n)
        rows=[];inline=False
        for line in code.split('\n'+n+':',1)[1].splitlines():
            tag=line.strip()
            if tag==';APP':inline=True
            elif tag==';NO_APP':inline=False
            elif tag.startswith('.size'):break
            else:
                op=' '.join(line.partition(';')[0].split())
                if op and not op.endswith(':'):rows.append((inline,op))
        require(not inline and rows==[
            (True,'pushn %r15'),(True,'ld.w %r0, %alr'),(True,'ld.w %r1, %ahr'),(True,'pushn %r1'),
            (False,'ld.w %r7, %sp'),(True,'ext 72'),(True,'ext 0'),(True,'ld.w %r0, 0'),(True,'ld.w %sp, %r0'),
            (False,'ld.w %r6, '+str(reason)),(False,'call '+BODY),(True,'brk'),(False,'ret')],
            'actual compiler and CPU instructions '+n)


def verify_producers(src,out,include_dirs=()):
    dst=Path(out)/'fault-producers.s'
    subprocess.run([config.TOOLCHAIN/'clang.exe','--target=s1c33-none-elf','-Oz','-ffreestanding',
                    '-fno-builtin','-fno-stack-protector','-Werror','-I',str(src),
                    *[x for d in include_dirs for x in ('-I',str(d))],
                    '-S',Path(src)/'fault_entries.c','-o',dst],check=True)
    emitted(dst.read_text())
