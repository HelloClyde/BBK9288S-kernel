"""Narrow proof for the superseded native UART write-to-TX jump.

The one short JP belongs to the original UARTWrite, now replaced at both
of its callers. Only that exact JP may retain its original bytes. The
selected vector and the synthetic PSR/PC hand-off use the same linked
C TX entry. A different edge inventory invalidates this proof.
"""
import re,struct
from native_flow import Image,encoded_branch
from typed_uart_vectors import TX,provider,selected,sha,check,frame,validate_body,validate_uart_types
from uart_write_audit import ENTRY,BODY,CPU,validate_frame,validate_body as write_body,validate_types
START,JP,IRQ,END=0x2068900,0x2068976,0x206897a,0x20689d4
DIRECT,API,VEC=0x205a4fc,0x20009c8,0x20000e8

def active(spec):
    return any(f['name']==TX for f in spec['functions'])

def observe(incoming,i,value):
    if value is None or not START<=value<END:return
    if START<=i.address<IRQ and value<IRQ:return
    if IRQ<=i.address<END and value>=IRQ:return
    incoming.append((i.address,value,i.word,i.ext))

def is_original_tail(i):
    check((i.address,i.word,i.ext,i.target,i.base,i.delayed)==(JP,0x1e02,(),IRQ,'jp',False),'retired branch identity')

def verify(spec,memory,rebuilt,syms,incoming,pointer_names,src,out,include_dirs=()):
    if not active(spec):return None
    base=memory.base
    check(base==0x2000000 and sha(memory.body)=='391e92469c273c6bf602179714e607baa5c18092db27595dc413a450b0f337e0','factory image mismatch')
    check(sha(memory.body[START-base:IRQ-base])=='a0dc33d2c609f59cde7ed0e5bf55bce9d9e1246b39b1b9c82fcd536098e7600f','stock UARTWrite')
    write={'name':ENTRY,'start':hex(START),'end':hex(IRQ),'source':'uart_write.c','cpu_boundary':CPU,'return':'int'}
    owned=[f for f in spec['functions'] if f['name'] in (ENTRY,TX) or int(f['start'],0)<END and int(f['end'],0)>START]
    check(sorted(owned,key=lambda f:f['start'])==[write,provider(58)],'expected both exact CPU providers')
    check([x for x in spec['ROM_uart_interrupt_vector_slots']if x['provider']==TX]==[selected(58)],'TX selector')
    for key in ('bindings','imports'):
        for name,value in spec[key].items():
            check(name not in (ENTRY,TX) and not(value.startswith('0x') and START<=int(value,16)<END),'binding reaches retired range')
    check(incoming==[(DIRECT,START,0x1d00,(0,114)),(JP,IRQ,0x1e02,())],'unexpected incoming transfer or address constructor')
    check(memory.decode(START-2).word==0x640 and memory.decode(IRQ-2).word==0x640,'possible fallthrough')
    is_original_tail(memory.decode(JP))
    # All byte offsets, including unaligned data. The only literals in this
    # interval are GUI[0x6a4] and hardware vector 58.
    def references(data):
        return [base+x.start()for x in re.finditer(rb'(?=[\x00-\xd3]\x89\x06\x02)',data)]
    check(references(memory.body)==[VEC,API] and references(rebuilt)==[],'unexpected literal in retired range')
    check(memory.read32(API)==START and memory.read32(VEC)==IRQ and
          pointer_names[API]==ENTRY and pointer_names[VEC]==TX,'mistyped pointer ownership')
    w,t=syms[ENTRY],syms[TX]
    check(w!=t and all(0x2396000<=x<base+len(rebuilt) for x in (w,t)),'not relocated into C code')
    final=Image(rebuilt,base,memory.start,base+len(rebuilt),memory.opcodes)
    check(final.read32(API)==w and final.read32(VEC)==t,'unpatched SDK slot or vector')
    call=memory.decode(DIRECT)
    check(rebuilt[DIRECT-base:DIRECT-base+6]==struct.pack('<3H',*encoded_branch(call.word,call.ext,call.pc,w)) and
          final.decode(DIRECT).target==w and final.decode(DIRECT+6).word==0x6c08,'wrong direct CALL.d or delay slot')
    check(rebuilt[START-base-2:IRQ-base]==memory.body[START-base-2:IRQ-base],'retired UARTWrite bytes changed')
    is_original_tail(final.decode(JP))
    check(syms[BODY]==w+40 and syms[TX+'_body']==t+20,'misplaced C bodies')
    validate_types(spec,src,out,include_dirs)
    validate_frame(final,w,w+40,w+40,syms)
    write_body(final,w+40,104,syms)
    frame(final,t,t+20,'uart_transmit_ros',t+20,syms)
    validate_body(final,t+20,66,'uart_transmit_ros',syms)
    return dict(retained_original_jump=hex(JP),original_word='0x1e02',only_native_CALL=hex(DIRECT),
        API_slot=hex(API),vector=hex(VEC),linked_UARTWrite=hex(w),linked_TX_vector_and_R5=hex(t),
        original_literal_count=2,final_literal_count=0,original_CPU_frame_unchanged=True,
        scope='Pinned firmware only. No claim for external code calling private offsets.')
