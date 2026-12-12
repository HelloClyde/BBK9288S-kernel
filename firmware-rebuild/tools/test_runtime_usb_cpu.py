"""Three architectural leaves: real IRQ/HALT/RETI/RET, not C algorithms.

The caller owns the three stopped guests and code loading. Physical IRQ/timer
configuration is an explicit fixture input; it and the D4 vector are restored.
Architectural register results and actual hardware frames remain unmodified.
"""
from contextlib import contextmanager
from pathlib import Path
import json,time
import usb_cpu_oracle as oracle
from test_c_recovery import STOP

FAMILY_FUNCTIONS = ('native_usb_halt3','native_usb_ie_set','native_usb_ie_clear')
VOID_CONTRACTS = FAMILY_FUNCTIONS
REQUIRED_SUBJECT_COVERAGE = FAMILY_FUNCTIONS
EXTRA_EXERCISES = ('exercise_HALT','exercise_IE_clients')
EXPECTED_COUNTS = {'exercise':{'cases':512,'function_calls':512},
                   'exercise_HALT':{'cases':7,'function_calls':7},
                   'exercise_IE_clients':{'cases':2,'function_calls':2}}
REQUIRED_C_PROVIDERS = (*FAMILY_FUNCTIONS,'native_usb_timer0_irq','native_usb_cbi_status_wait',
                        'native_usb_decode_irq_flags','native_usb_bot_reset_request')
REQUIRES_QEMU_ARGS = ('-cpu','c33l05,exit-on-halt=off')
_MISSING = object()
# Timer1 control/clock, ITC wiring/flags, USB-MMIO and the temporary IRQ vector.
_REGIONS = ((0x40140,0x80),(0x40260,0x50),(0x1000000,0x100),(0x20000d4,4))

def _debug_pause_continue(remote):
    """Run real instructions, then make a standard RSP debug pause.

    The same receiver owns every ACK/checksum byte. This does not write a CPU
    register, instruction, stack frame or return address. Wall time is only
    a scheduling opportunity; the subsequent full-register observation is
    what proves that the actual HALT instruction has executed.
    """
    remote.sock.sendall(b'$c#63');assert remote.recv_exact(1)==b'+','continue ACK'
    time.sleep(.001);remote.sock.sendall(b'\x03')
    while remote.recv_exact(1)!=b'$':pass
    payload=bytearray()
    while True:
        byte=remote.recv_exact(1)
        if byte==b'#':break
        payload.extend(byte);assert len(payload)<4096,'debug-stop packet too long'
    assert int(remote.recv_exact(2),16)==sum(payload)&255,'debug-stop checksum'
    remote.sock.sendall(b'+');response=payload.decode()
    assert response.startswith(('T02','S02')),('unexpected stop before timer RUN',response)
    return response

def observe_real_HALT_wait(remote,before):
    assert remote.read(before[16],2)==b'\x80\0','controlled timer arm must precede an actual HALT opcode'
    expected=list(before);expected[16]+=2;pauses=[]
    for _ in range(20):
        response=_debug_pause_continue(remote);actual=remote.regs();pauses.append({'stop':response,'PC':hex(actual[16])})
        if actual==before:continue
        assert actual==expected,('actual HALT changed unexpected CPU state',actual,expected)
        break
    else:raise AssertionError('actual HALT did not execute before controlled wake')
    # A second real continue with the timer still stopped must remain at the
    # same full21 context. Thus the debugger pause did not wake the HALT.
    response=_debug_pause_continue(remote);waiting=remote.regs()
    assert waiting==expected,('CPU progressed without the hardware timer',waiting,expected)
    return {'before_full21':before,'after_actual_HALT_full21':expected,
        'prefix_debug_pauses':pauses,'no_timer_continue_stop':response,
        'without_timer_full21_unchanged':True,'no_post_init_CPU_or_frame_write':True}

@contextmanager
def hardware_scope(guests):
    """Stopped timer controls and a zero ITC factor bank are required inputs.

    Pending flags are W1C and cannot be recreated by writing a saved one.
    Therefore a nonquiescent caller is rejected before any mutation. Only
    real hardware reload/preset and W1C operations restore the fixture; CPU
    registers, frames, return addresses and oracle cases are never changed.
    """
    saved=[];evidence=[]
    for guest in guests:
        remote=guest.remote
        args=getattr(getattr(guest,'process',None),'args',())
        assert '-cpu'in args and args[args.index('-cpu')+1]==REQUIRES_QEMU_ARGS[1], 'real HALT requires exit-on-halt=off'
        assert not any(remote.read(0x40280,0x30)), 'CPU3 requires quiescent zero ITC pending-factor bank40280..402AF'
        assert all(not(remote.read(0x40160+4*i,1)[0]&1)for i in range(8)), 'CPU3 requires stopped timer controls40160..4017C'
        values=[(at,remote.read(at,size))for at,size in _REGIONS]
        command=remote.command
        write=remote.write
        instance_command=getattr(remote,'__dict__',{}).get('command',_MISSING)
        instance_write=getattr(remote,'__dict__',{}).get('write',_MISSING)
        initial_BPs=set(getattr(remote,'active',{STOP}))
        namespace=getattr(remote,'_usb_task_watch_ranges',_MISSING)
        prior_watches=list(namespace)if namespace is not _MISSING else []
        initial_watches=set(getattr(remote,'watches',prior_watches))|set(prior_watches)
        touched_BPs={};touched_watches={}
        arm_events=[]
        pending_arm=[]
        def tracked(text,_command=command,_BPs=touched_BPs,_watches=touched_watches,_remote=remote,_write=write,_pending=pending_arm,_events=arm_events):
            if text=='c'and _pending:
                event=_pending.pop();event['HALT_wait_proof']=observe_real_HALT_wait(_remote,event.pop('context'))
                _write(0x40164,b'\x01');event['running']={'timer':_remote.read(0x40164,3).hex(),'factor':_remote.read(0x40285,1).hex()}
            result=_command(text)
            if result=='OK':
                if text.startswith(('Z0,','z0,')):_BPs[int(text.split(',')[1],16)]=text[0]=='Z'
                elif text.startswith(('Z4,','z4,')):
                    fields=text.split(',');_watches[(int(fields[1],16),int(fields[2],16))]=text[0]=='Z'
            return result
        def arm_after_actual_HALT(address,data,_write=write,_remote=remote,_pending=pending_arm,_events=arm_events):
            if address==0x40164 and data==b'\x03':
                assert not _pending,'overlapping controlled timer arms'
                before={'timer':_remote.read(0x40164,3).hex(),'factor':_remote.read(0x40285,1).hex()}
                assert before['factor']=='00',('pending before controlled timer arm',before)
                context=list(_remote.regs());_write(address,b'\x02')
                event={'requested_CTRL':3,'actual_real_MMIO_sequence':[2,1],
                    'RUN_policy':'after observed actual HALT and an unchanged no-timer continuation',
                    'before':before,'preset':{'timer':_remote.read(0x40164,3).hex(),'factor':_remote.read(0x40285,1).hex()},'context':context}
                _events.append(event);_pending.append(event);return None
            return _write(address,data)
        saved.append(dict(guest=guest,remote=remote,command=command,write=write,instance_command=instance_command,instance_write=instance_write,
            values=values,initial_BPs=initial_BPs,initial_watches=initial_watches,namespace=namespace,
            prior_watches=prior_watches,BPs=touched_BPs,watches=touched_watches,
            void_identity=getattr(guest,'void_entries',_MISSING),void_values=set(getattr(guest,'void_entries',set())),tracked=tracked,tracked_write=arm_after_actual_HALT,arm_events=arm_events))
    try:
        for row in saved:
            r=row['remote'];r.command=row['tracked'];r.write=row['tracked_write']
            for at,size in row['initial_watches']:assert r.command(f'z4,{at:x},{size:x}')=='OK'
            if row['namespace']is not _MISSING:delattr(r,'_usb_task_watch_ranges')
        yield evidence
    finally:
        errors=[]
        def attempt(label,operation):
            try:return operation()
            except Exception as error:errors.append(RuntimeError(label+': '+repr(error)))
        for index,row in reversed(list(enumerate(saved))):
            guest=row['guest'];r=row['remote'];command=row['command'];values=row['values'];event={'guest':index,'quiescent_pending_precondition':True,'timer_arm_events':row['arm_events'],'W1C':[],'readback_regions':[]};evidence.append(event)
            # Retain the exact caller receiver and its original command lookup.
            r.command=row['tracked'];r.write=row['write']
            try:
                attempt('stop timer1',lambda:r.write(0x40164,b'\0'))
                for (at,size),active in row['watches'].items():
                    desired=(at,size)in row['initial_watches']
                    if active!=desired:
                        def watch(at=at,size=size,desired=desired):assert command(f'{"Z4"if desired else"z4"},{at:x},{size:x}')=='OK'
                        attempt('restore watch '+hex(at),watch)
                for at,active in row['BPs'].items():
                    desired=at in row['initial_BPs']
                    if active!=desired:
                        def bp(at=at,desired=desired):assert command(f'{"Z0"if desired else"z0"},{at:x},2')=='OK'
                        attempt('restore BP '+hex(at),bp)
                for at,data in reversed(values):attempt('restore MMIO '+hex(at),lambda at=at,data=data:r.write(at,data))
                timer=next(data for at,data in values if at==0x40140)
                def restore_count():
                    # Count40166 is read-only. Preset with its saved count,
                    # restore reload and stopped control, then acknowledge any
                    # actual pending bit produced by that real preset.
                    r.write(0x40164,b'\0');r.write(0x40165,timer[0x26:0x27]);r.write(0x40164,b'\x02')
                    r.write(0x40165,timer[0x25:0x26]);r.write(0x40164,timer[0x24:0x25])
                    for flag in (0x40285,0x402a9):
                        pending=r.read(flag,1)[0]
                        if pending:
                            r.write(flag,bytes([pending]));after=r.read(flag,1)[0]
                            event['W1C'].append({'address':hex(flag),'before':pending,'write':pending,'after':after})
                            assert after==0,('real W1C did not clear fixture pending',hex(flag),pending,after)
                    assert not any(r.read(0x40280,0x30)), 'unexpected pending factor after timer restoration'
                attempt('restore real timer count/W1C',restore_count)
                namespace=row['namespace']
                if namespace is _MISSING:
                    if hasattr(r,'_usb_task_watch_ranges'):delattr(r,'_usb_task_watch_ranges')
                else:
                    if isinstance(namespace,list):namespace[:]=row['prior_watches']
                    r._usb_task_watch_ranges=namespace
                identity=row['void_identity']
                if identity is _MISSING:
                    if hasattr(guest,'void_entries'):delattr(guest,'void_entries')
                else:
                    if isinstance(identity,set):identity.clear();identity.update(row['void_values'])
                    guest.void_entries=identity
                guest.remote=r
                def verify():
                    for at,data in values:
                        actual=r.read(at,len(data));assert actual==data,{'restored_region':hex(at),'differences':[
                            {'at':hex(at+i),'saved':old,'actual':new}for i,(old,new)in enumerate(zip(data,actual))if old!=new]}
                        event['readback_regions'].append(hex(at))
                    assert guest.remote is r and getattr(guest,'void_entries',_MISSING)is identity
                    assert set(getattr(guest,'void_entries',set()))==row['void_values']
                attempt('verify caller boundary',verify)
            finally:
                if row['instance_command']is _MISSING:
                    if 'command'in getattr(r,'__dict__',{}):delattr(r,'command')
                else:r.command=row['instance_command']
                if row['instance_write']is _MISSING:
                    if 'write'in getattr(r,'__dict__',{}):delattr(r,'write')
                else:r.write=row['instance_write']
        if errors:raise ExceptionGroup('CPU3 boundary restoration failed; all guests attempted',errors)


def _run(guests,lookup,out,entry,cases):
    for index in (1,2):
        assert all(name in lookup[index]and lookup[index][name]!=lookup[0][name]for name in REQUIRED_C_PROVIDERS)
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    with hardware_scope(guests)as boundary:result=getattr(oracle,entry)(guests,lookup,out)
    (out/'hardware-restore-validation.json').write_text(json.dumps({'result':'PASS','guests':boundary},indent=2)+'\n')
    result.update(case_count=len(result['cases']),function_calls=sum(result['per_function'].values()))
    assert result['result']=='PASS'and result['case_count']==result['function_calls']==cases
    result['scope']={'caller_owns_guests_code_loading_and_transport':True,
        'actual_IRQ_HALT_RETI_RET_no_PC_frame_or_return_stub_injection':True,
        'timer_ITC_USB_MMIO_vector_and_debugger_fixture_restored':True,
        'no_ordinary_C_algorithm_entry_added':True,'physical_device':False}
    return result

def exercise(guests,lookup,out):
    return _run(guests,lookup,out,'exercise_IE',512)

def exercise_HALT(guests,lookup,out):
    return _run(guests,lookup,out,'exercise_HALT',7)

def exercise_IE_clients(guests,lookup,out):
    return _run(guests,lookup,out,'exercise_IE_clients',2)
