"""Pinned C33 vector contracts for UART error, RX and TX."""
from pathlib import Path
import hashlib,re,subprocess
from native_flow import Image
from c_type_introspection import parse_one
from link_c_module import config

PIN='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
ERROR='native_uart_ErrorIRQ'
RX='native_uart_ReceiveIRQ'
TX='native_uart_TransmitIRQ'
CAT={
    56:(ERROR,0x2068a50,0x2068a66,'uart_error_irq.c','uart_error_reti',
        'afd6e24b6c8ddc272cad1a5b578f1863e710e73563c998414b2e1a6344e0fb8e'),
    57:(RX,0x20689d4,0x2068a50,'uart_receive_irq.c','uart_receive_ros',
        'aa949c204cf2942dc288a34bed9bf7165ef4f4d3e0c8c05838cc7ad898eb7e9e'),
    58:(TX,0x206897a,0x20689d4,'uart_transmit_irq.c','uart_transmit_ros',
        '34f059afd1566c5dfc9a9ed31959f20a7eecd4fa7f970126ab88d06de385cac9')}
def sha(b):return hashlib.sha256(b).hexdigest()
def check(ok,detail):
    if not ok:raise ValueError('UART IRQ '+detail)
def selected(vec):
    n,s,e,src,kind,digest=CAT[vec]
    return {'address':hex(0x2000000+4*vec),'provider':n,'original_target':hex(s),'kind':kind}
def provider(vec):
    n,s,e,src,kind,digest=CAT[vec]
    return {'name':n,'start':hex(s),'end':hex(e),'source':src,'return':'context_transfer',
            'cpu_boundary':{'kind':kind,'body':n+'_body','body_section':'.c_body_'+n}}

def validated_uart_slots(body,base,spec,memory):
    check(spec['source_sha256']==PIN and base==0x2000000,'wrong input')
    out={};expected=[]
    for vec,(name,start,end,src,kind,digest) in CAT.items():
        matches=[f for f in spec['functions']if f['name']==name or int(f['start'],0)<=start<int(f['end'],0)]
        if not matches:continue
        check(matches==[provider(vec)],'wrong provider, ABI or native range')
        row=selected(vec);expected.append(row)
        addr=base+4*vec
        check(memory is not None and memory.body==body and memory.base==base and memory.read32(addr)==start,'vector location')
        check(sha(body[start-base:end-base])==digest,'original bytes')
        flow=memory.trace(start)
        check(not flow['unresolved'] and not flow['external_transfers'] and max(i.end for i in flow['instructions'].values())==end,'original IRQ flow')
        check(set(flow['calls'])==({0x2092c98,0x209252a,0x2094f34} if vec in (57,58) else set()),'original ROS edges')
        out[addr]=dict(original_target=hex(start),table_kind=kind,interrupt_provider=name,
            body_provider=name+'_body',vector_number=vec,hardware_role='UART error'if vec==56 else 'UART RX' if vec==57 else 'UART TX',
            native_entry_sha256=digest,evidence='typed_uart_vectors.py CAT',catalog_sha256=sha(Path(__file__).read_bytes()),
            ordinary_CALL_ABI=False,uart_irq=True)
    observed=spec.get('ROM_uart_interrupt_vector_slots',[])
    check(sorted(observed,key=lambda r:r['address'])==expected,'missing, extra or reordered vector identity')
    return out

def validate_uart_types(spec,slots,src,out,include_dirs=()):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);proof=[]
    for r in slots.values():
        name=r['interrupt_provider'];body=r['body_provider']
        source=Path(src)/CAT[r['vector_number']][3]
        ast=parse_one(source.resolve(),out,False,include_dirs=include_dirs)
        sig={'return':'void','parameters':[],'unspecified_parameters':False,'variadic':False}
        ros=name in (RX,TX)
        for symbol,frame in [(name,not ros),(body,False)]:
            rows=[d for d in ast['declarations']if d['name']==symbol and d['definition']]
            check(len(rows)==1 and rows[0]['signature']==sig and not rows[0]['noreturn'],'wrong C type '+symbol)
            check('NakedAttr'not in rows[0]['attributes'] and rows[0]['contains_inline_assembly']==frame,'wrong assembly boundary')
            if frame:
                check(rows[0]['attributes']==['NoInlineAttr','SectionAttr','UsedAttr'],'IRQ transfer attributes '+symbol)
                edges=[(x['callee'],x['visible_type'])for x in ast['function_references']if x['caller']==symbol]
                check(edges==[(body,'void (void)'),('__builtin_unreachable','void (void) __attribute__((noreturn))')],
                      'IRQ transfer must call only its own body before RETI')
            if ros and symbol==name:
                check(rows[0]['attributes']==['DisableTailCallsAttr','NoInlineAttr','SectionAttr','UsedAttr'],'IRQ C entry attributes '+name)
                chain=[(x['callee'],x['visible_type'])for x in ast['function_references']if x['caller']==name]
                check(chain==[(n,'void (void)')for n in ('native_ros_ent_int',body,'native_ros_ret_int')],'IRQ C entry calls '+name)
        refs=[x['callee']for x in ast['function_references']if x['caller']==body]
        check(refs==['physical_atomic_set']+(['native_ros_set_flg']if name in (RX,TX) else []),'different C body references')
        proof.append(dict(interrupt_provider=name,body_provider=body,signature=sig,naked=False,C_ROS_entry=ros,C_IRQ_call=not ros,ordinary_CALL_ABI=False,source_sha256=ast['source_sha256']))
    return proof

def check_call(i,target):
    delta=target-i.pc
    check(i.base=='call' and not i.delayed and i.relative and i.target==target and
          i.word==(0x1c00|((delta>>1)&255)) and i.ext==((delta>>19)&8191,(delta>>9)&8191),
          'wrong C33 CALL, EXT or target')
def frame(memory,entry,end,kind,body,targets):
    check(kind in ('uart_error_reti','uart_receive_ros','uart_transmit_ros') and end-entry==20 and body==end,'entry extent')
    error=kind=='uart_error_reti'
    expected=([0x8402,0x5c0a,0x5c1b,'body',0x501b,0x500a,0x8002,0x04c0] if error else
              ['native_ros_ent_int','body','native_ros_ret_int',0x640])
    at=entry;ins=[]
    for word in expected:
        i=memory.decode(at)
        if isinstance(word,str):
            target=body if word=='body'else targets[word]
            check_call(i,target)
        else:check(i.word==word and not i.ext,'unexpected raw frame word')
        ins.append({'address':hex(at),'instruction':i.text,'EXT':list(i.ext)})
        at=i.end
    check(at==end,'incorrect frame tail')
    extent={'CPU_assembly_bytes':4,'C_IRQ_pair_bytes':10,'C_IRQ_call_bytes':6} if error else {'C_ROS_entry_bytes':20}
    return dict(kind=kind,**extent,C_body=hex(body),instructions=ins,
        machine_own_frame_max_bytes=8 if error else 0,balanced_exit_paths=1,stack_operations=[],
        exact_CPU_instruction_template_verified=True,business_logic_in_boundary=False,
        RETI_restores_saved_PSR_and_caller_PC=error,ordinary_CALL_ABI=False,
        context_frame_contract=dict(hardware_PSR_PC_bytes=8,C_body_return_PC_bytes=4,
            saved_pair='R10 R11' if error else 'ROS ent_int saves 68 bytes on IRQ bank',
            terminal_edge='RETI' if error else 'CALL ret_int, RET unreachable'))

def validate_body(memory,body,size,kind,targets):
    data=memory.body[body-memory.base:body-memory.base+size]
    if kind=='uart_error_reti':
        check(size==20 and sha(data)=='ae3ace622c22e4fe0fd367af1dd0dfe462f2666c128cc2a9c48ef7022a725d8a','error leaf must use R10 and R11 only')
    elif kind=='uart_transmit_ros':
        check(size==66,'TX body extent')
        check_call(memory.decode(body+58),targets['native_ros_set_flg'])
        check(sha(data[:58]+bytes.fromhex('00c000c0001c')+data[64:])=='97ca0d22c672145eb0f623c7e356ae8a8de7fea2f9809d7ddc987a459588a217','TX body bytes')
    else:
        check(kind=='uart_receive_ros' and size==102,'RX body extent')
        i=memory.decode(body+94)
        check_call(i,targets['native_ros_set_flg'])
        check(sha(data[:94]+bytes.fromhex('00c000c0001c')+data[100:])=='4aaa721ab7542d0bf199b09ff9ec7c5373ca332afa700818d29c2d7e02b0af7c','RX body bytes')
    return dict(actual_code_sha256=sha(data),entry_own_stack_bytes=0)

def validate_uart_module(slots,directory,module,opcodes):
    directory=Path(directory);data=(directory/'C-probe.bin').read_bytes();base=int(module['address'],16)
    check(sha(data)==module['sha256'],'module hash')
    image=Image(data,base,base,base+len(data),opcodes)
    syms={n:int(v,16)for n,v in module['symbols'].items()}
    headers=subprocess.check_output([config.TOOLCHAIN/'llvm-readelf.exe','--sections','--wide',directory/'C-probe.elf'],text=True)
    sections={}
    for line in headers.splitlines():
        m=re.match(r'\s*\[\s*\d+\]\s+(\S+)\s+PROGBITS\s+([0-9a-fA-F]+)\s+\S+\s+([0-9a-fA-F]+)',line)
        if m:sections[m[1]]=(int(m[2],16),int(m[3],16))
    proof=[]
    for row in slots.values():
        name=row['interrupt_provider'];kind=row['table_kind'];entry=syms[name]
        body=int(module['C_bodies'][row['body_provider']],16)
        check(image.inside(entry) and image.inside(body),'entry or body outside module')
        check(sections['.c_'+name]==(entry,20) and sections['.c_body_'+name][0]==body,'module symbol does not match section')
        size=sections['.c_body_'+name][1]
        proof.append(dict(interrupt_provider=name,body_provider=row['body_provider'],module_sha256=module['sha256'],
                          **frame(image,entry,entry+20,kind,body,syms),**validate_body(image,body,size,kind,syms)))
    return proof
