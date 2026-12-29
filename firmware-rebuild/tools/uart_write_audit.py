"""Exact GUI UART write/interrupt handoff. Never treat IRQ 58 as a CALL."""
from pathlib import Path
import hashlib
from c_type_introspection import parse_one

ENTRY='native_gui_UARTWrite'
BODY=ENTRY+'_body'
KIND='uart_write_irq_handoff'
TX='native_uart_TransmitIRQ'
CPU={'kind':KIND,'body':BODY,'body_section':'.c_body_'+ENTRY}

def require(cond,message):
    if not cond:raise ValueError('UART write '+message)

def validate_types(spec,src,out,include_dirs=()):
    functions=spec['functions']
    rows=[f for f in functions if f['name']==ENTRY or f.get('cpu_boundary',{}).get('kind')==KIND]
    if not rows:return []
    require(len(rows)==1,'duplicate provider')
    f=rows[0]
    require((f['name'],int(f['start'],0),int(f['end'],0),f['source'],f['return'],f['cpu_boundary'])==
        (ENTRY,0x2068900,0x206897a,'uart_write.c','int',CPU),'wrong provider range or CPU contract')
    from typed_uart_vectors import provider,selected
    tx=[r for r in functions if r['name']==TX]
    if tx:
        require(TX not in spec['imports'] and tx==[provider(58)] and
                [r for r in spec['ROM_uart_interrupt_vector_slots']if r['provider']==TX]==[selected(58)],'wrong C TX vector')
    else:require(int(spec['imports'].get(TX,'0'),0)==0x206897a,'expected exact native TX vector')
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    actual=parse_one((Path(src)/f['source']).resolve(),out,False,include_dirs=include_dirs)
    defs=[]
    for name,ret in [(ENTRY,'int'),(BODY,'unsigned long long'),(TX,'void')]:
        ds=[d for d in actual['declarations']if d['name']==name]
        require(len(ds)==1 and ds[0]['definition']==(name!=TX),'wrong definition count '+name)
        d=ds[0]
        params=['const unsigned char *','int','int *']if name!=TX else []
        require(d['signature']=={'return':ret,'parameters':params,'variadic':False,'unspecified_parameters':False},'ABI mismatch '+name)
        require('NakedAttr'not in d['attributes']and d['contains_inline_assembly']==(name==ENTRY)
                and not d['noreturn'],'incorrect CPU use '+name)
        if name!=TX:
            require(d['attributes']==['NoInlineAttr','SectionAttr','UsedAttr'],'incorrect wrapper attributes '+name)
        defs.append(dict(name=name,signature=d['signature'],naked=False,source_sha256=actual['source_sha256']))
    require([(r['callee'],r['visible_type'])for r in actual['function_references']if r['caller']==ENTRY]==[
        (BODY,'uart_write_result (const unsigned char *, int, int *)'),
        ('__builtin_unreachable','void (void) __attribute__((noreturn))')],'incorrect C handoff or terminal')
    require([r['callee']for r in actual['function_references']if r['caller']==BODY]==
        ['physical_atomic_clear','physical_atomic_set',TX],'unexpected body references')
    return defs

def validate_frame(memory,entry,end,body,targets):
    require(end-entry==40 and body==end,'CPU/body positions')
    require(targets[TX]==memory.read32(0x20000e8) and (targets[TX]==0x206897a or 0x2396000<=targets[TX]<memory.base+len(memory.body)),'TX vector 58 mismatch')
    # The original CALL PC remains at S. The only ordinary CALL uses a
    # temporary slot at S-4 to keep the pointer for the final CMP. Its
    # return discards its own S-8 PC. Success builds [PSR,PC] at S-4.
    prefix=[0x8401,0x5c08,None,0x6804,0x1805,0x5008,0x6808,0x8001,0x0640,
            0x5008,0x6808,0x0200,0xa400,0x5c10,0x6c00,0xa000,0x0240,0x0685]
    rows=[];at=entry
    for word in prefix:
        i=memory.decode(at)
        if word is None:
            require(i.word==0x1c10 and i.ext==(0,0) and i.target==body and i.end-at==6,'body CALL changed')
        else:
            require(i.word==word and not i.ext and i.end-at==2,'unexpected CPU instruction at '+hex(at))
        rows.append({'address':hex(at),'instruction':i.text,'EXT':list(i.ext)})
        at=i.end
    require(at==end and memory.decode(entry+12).target==entry+22,'IRQ path R8 reload')
    return dict(kind=KIND,CPU_assembly_bytes=18,C_UART_write_entry_bytes=22,C_body=hex(body),instructions=rows,
        exact_CPU_instruction_template_verified=True,business_logic_in_boundary=False,
        machine_own_frame_max_bytes=8,balanced_exit_paths=2,stack_operations=[],
        context_frame_contract=dict(closed_path='R4=-4, ordinary RET',success_path='R4=0, JP R5 to IRQ vector 58, ROS terminal return',
            caller_PC_at_S=True,success_PSR_at_S_minus_4=True,saved_R0_scratch_at_S_minus_8=True,
            body_CALL_PC_at_S_minus_8=True,volatile_pointer_slot_becomes_PSR_on_success=True,ordinary_CALL_to_IRQ=False,condition_flags='CMP original R8,0 before save'))

def validate_body(memory,body,size,targets):
    require(size==104,'changed body size')
    b=memory.body[body-memory.base:body+size-memory.base]
    require(hashlib.sha256(b[:80]+bytes.fromhex('00c000c0056c')+b[86:]).hexdigest()==
        '5e74171b1d59fc230bd82c090f7b3252aba064084cd31d41f52b7222f6d08283','pinned C33 queue loop/return pair changed')
    i=memory.decode(body+80)
    require(i.word&0xfc0f==0x6c05 and len(i.ext)==2 and
            (i.ext[0]<<19|i.ext[1]<<6|(i.word>>4&63))==targets[TX]==memory.read32(0x20000e8),'R5 is not IRQ 58')
    flow=memory.trace(body)
    require(not flow['calls'] and not flow['unresolved'] and not flow['external_transfers'] and
            sum(i.end-i.address for i in flow['instructions'].values())==size and
            all(body<=a<body+size for a in flow['instructions']),'not a closed ordinary leaf')
    return {'C33_body_byte_pinned_except_ABS_HML':True,'R5_TX_vector':hex(targets[TX]),'normal_CALLs':0}
