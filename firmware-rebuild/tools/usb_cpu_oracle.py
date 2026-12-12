"""Frozen CPU3 exercises; caller transport and code-loading live outside."""
import collections,gzip,hashlib,json,random,struct
from usb_cpu_fixture import *

def release_watches(guests):
    for g in guests:
        ranges=getattr(g.remote,'_usb_task_watch_ranges',None)
        if ranges:
            for at,size in ranges:assert g.remote.command(f'z4,{at:x},{size:x}')=='OK'
            del g.remote._usb_task_watch_ranges


def exercise_IE(guests,lookup,out):
    records=[];counts=collections.Counter();rng=random.Random(92886353)
    for name in['native_usb_ie_set','native_usb_ie_clear']:
        for il in range(8):
            for ie in[0,16]:
                for ccr in range(16):
                    psr=il*256+ie+ccr;initial=[rng.getrandbits(32)for _ in range(21)];initial[17]=psr;initial[18]=STACK;results=[]
                    for index,g in enumerate(guests):
                        r=g.remote;v=list(initial);v[16]=lookup[index][name];r.write(STACK-8,w(0x938abfd2)+w(0xeeeeeeee)+w(STOP));r.setregs(v);answer=r.command('c');at=r.regs();expected=list(v);expected[16]=STOP;expected[17]=psr|16 if name=='native_usb_ie_set'else psr&~16;expected[18]=STACK+4;assert answer.startswith(('T05','S05'))and at==expected,(name,index,psr,at,expected)
                        assert r.read(STACK-8,12)==w(0x938abfd2)+w(v[0])+w(STOP);results.append(at)
                    assert results[1:]==results[:1]*2;counts[name]+=1;records.append({'function':name,'incoming_PSR':psr,'full21_registers_and_exact_PSR':True,'R0_saved_in_actual4B_frame':True,'digest':hashlib.sha256(json.dumps(results[0]).encode()).hexdigest()})
    return {'result':'PASS','cases':records,'per_function':dict(counts),'all16_CCRs_all8_ILs_both_IE_values':True,'no_PSR_or_register_masking':True}


def exercise_HALT(guests,lookup,out):
    records=[];raw=[];rng=random.Random(92886354)
    for client,psr in[(None,p)for p in[0x10,0x1f,0x110,0x11f,0x510,0x51f]]+[('native_usb_cbi_status_wait',0x10)]:
        inputs=[rng.getrandbits(32)for _ in range(21)];inputs[15]=0;inputs[17]=psr;inputs[18]=STACK;results=[];raw_case=[]
        for index,g in enumerate(guests):
            r=g.remote;r.write(DEV,bytes(0x200));r.write(DEV+0x17f,b'\x06');r.write(0x1000042,b'\x01');r.write(0x2308c3d,b'\0');r.write(0x40270,bytes(16));r.write(0x40285,b'\xff');r.write(0x40269,b'\x06');r.write(0x40275,b'\x02');r.write(0x4019e,b'\x96');r.write(0x40180,b'\x20');r.write(0x40181,b'\0');r.write(0x4014d,b'\x80');r.write(0x40164,b'\0');r.write(0x40165,b'\xff')
            entry=lookup[index]['native_usb_halt3'];irq=lookup[index]['native_usb_timer0_irq'];r.write(0x20000d4,w(irq));v=list(inputs);v[16]=lookup[index][client]if client else entry;r.write(STACK,w(STOP));r.setregs(v);guards={0x2084d32,0x2084d3a,0x2084d46}if index else set();active=set(guards);events=[];raw_events=[]
            for pc in active:assert r.command(f'Z0,{pc:x},2')=='OK'
            try:
                if client:
                    assert entry not in active;assert r.command(f'Z0,{entry:x},2')=='OK';active.add(entry);answer=r.command('c');at=r.regs();assert at[16]==entry and at[6]==4,('actualCclient must reach C HALT alias, not oldbody',index,at);assert r.command(f'z0,{entry:x},2')=='OK';active.remove(entry);halt_context=list(at)
                else:halt_context=list(v)
                halt_sp=halt_context[18];caller_return=u32(r,halt_sp)
                for ordinal in range(1,4):
                    assert r.command(f'Z0,{irq:x},2')=='OK';active.add(irq);r.write(0x40164,b'\x03');answer=r.command('c');at=r.regs();assert at[16]==irq,('real timer must wake to actual IRQ provider',index,at)
                    frame=struct.unpack('<2I',r.read(at[18],8));factor=r.read(0x40285,1)[0];assert frame==(halt_context[17],entry+2*ordinal)and at[18]==halt_sp-8;assert at[:16]==halt_context[:16]and at[19:]==halt_context[19:]and at[17]==(halt_context[17]&~0x710)|0x600
                    r.write(0x40164,b'\0');raw_events.append({'ordinal':ordinal,'actual_irq_registers':at,'actual_hardware_frame':frame,'timer_factor_flag':factor});events.append({'ordinal':ordinal,'hardware_frame_PSR_exact':True,'automatic_hardware_PC_is_next_HALT_offset':2*ordinal,'full21_roundtrip_checked':True})
                    assert r.command(f'z0,{irq:x},2')=='OK';active.remove(irq);resume=entry+2*ordinal;assert r.command(f'Z0,{resume:x},2')=='OK';active.add(resume);answer=r.command('c');at=r.regs();expected=list(halt_context);expected[16]=resume;assert at==expected and r.read(DEV+0x3d,1)==bytes([ordinal]);assert r.command(f'z0,{resume:x},2')=='OK';active.remove(resume)
                assert r.command(f'Z0,{caller_return:x},2')=='OK';active.add(caller_return);answer=r.command('c');at=r.regs();expected=list(halt_context);expected[16]=caller_return;expected[18]=halt_sp+4;assert at==expected,'actual RET must pop original callerPC and preserve allotherCPU state'
                if caller_return!=STOP:
                    assert r.command(f'z0,{caller_return:x},2')=='OK';active.remove(caller_return);answer=r.command('c');at=r.regs();assert at[16]==STOP
                assert at[:4]==v[:4]and at[15]==v[15]and at[18]==STACK+4 and at[17]&~15==v[17]&~15
                results.append({'events':events,'device_RAM':r.read(DEV,0x200).hex(),'ordinary_client_ABI_high_PSR':at[:4]+[at[15],at[17]&~15,at[18]],'full_direct_HALTexit_context':at if not client else None});raw_case.append({'implementation':index,'actual_halt_entry_context':halt_context,'actual_caller_return_PC':hex(caller_return),'IRQ_frames':raw_events})
            finally:
                r.write(0x40164,b'\0')
                for pc in active:assert r.command(f'z0,{pc:x},2')=='OK'
                # STOP is owned by OracleGuest outside this test's watches.
                assert r.command(f'Z0,{STOP:x},2')=='OK'
        assert all(x==results[0]for x in results[1:]),(client,psr)
        name=client or'native_usb_halt3';records.append({'function':name,'PSR':psr,'real_HALT_instructions':3,'real_hardware_timer_IRQs':3,'real_ISR_RETI_and_RET':True,'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()});raw.append(raw_case)
    return {'result':'PASS','cases':records,'per_function':dict(collections.Counter(x['function']for x in records)),'raw_typed_context_provenance':raw,'no_manual_PC_or_frame_injection_after_initialization':True,'no_fake_RET':True,'timer_quiesced_at_each_ISR_entry_then_rearmed_just_before_nextHALT':True,'private_vector_D4_points_to_actual_USB_timer_IRQ':True,'CPU_option':'c33l05,exit-on-halt=off'}


def exercise_IE_clients(guests,lookup,out):
    records=[]
    for name in['native_usb_decode_irq_flags','native_usb_bot_reset_request']:
        ram,glob,ports,reg,ui=make_fixture(random.Random(92886355));results=[]
        for index,g in enumerate(guests):
            r=g.remote;r.write(RAM,ram);r.write(G,glob);r.write(REG,reg);r.write(UI,ui);r.write(0x1000000,ports);r.write(DEV+0x10,bytes(0x24));r.write(DEV+0x69,b'\0');r.write(DEV+0x54,b'\x02');r.write(0x1000030,bytes.fromhex('2100000000000000'));r.write(0x1000092,b'\x80')
            bus=UsbBus(r,[],True,True);bus.start();v=[0x13579bdf^i*0x01010101 for i in range(21)];v[15]=0;v[16]=lookup[index][name];v[17]=0x70f;v[18]=STACK;r.write(STACK,w(STOP));r.setregs(v);entries={lookup[index][n]:n for n in['native_usb_ie_clear','native_usb_ie_set']};active=set(entries)|({0x2084d32,0x2084d3a,0x2084d46}if index else set());pending={};events=[]
            for pc in active:assert r.command(f'Z0,{pc:x},2')=='OK'
            try:
                while True:
                    answer=r.command('c');at=r.regs();pc=at[16]
                    if'awatch:'in answer:bus.after(at,answer);continue
                    if pc==STOP:break
                    if pc in entries:
                        kind=entries[pc];assert r.command(f'z0,{pc:x},2')=='OK';active.remove(pc);ret=u32(r,at[18]);pending[ret]=(list(at),pc,kind);assert r.command(f'Z0,{ret:x},2')=='OK';active.add(ret);continue
                    assert pc in pending,('old imported body or unexpectedstop',name,index,hex(pc));before,entry,kind=pending.pop(pc);expected=list(before);expected[16]=pc;expected[18]+=4;expected[17]=before[17]|16 if kind.endswith('_set')else before[17]&~16;assert at==expected;events.append({'CPU_provider':kind,'all21_and_exact_PSR_effect':True});assert r.command(f'z0,{pc:x},2')=='OK';active.remove(pc);assert r.command(f'Z0,{entry:x},2')=='OK';active.add(entry)
                assert [e['CPU_provider']for e in events]==['native_usb_ie_clear','native_usb_ie_set'];assert at[:4]==v[:4]and at[15]==0 and at[18]==STACK+4 and at[17]&~15==0x710
                results.append({'events':events,'RAM':r.read(RAM,RAMSIZE).hex(),'ROS':r.read(G,GS).hex(),'register_fixture':r.read(REG,REGSIZE).hex(),'ports':r.read(0x1000000,256).hex(),'bus':bus.event(),'return':at[4]if name=='native_usb_bot_reset_request'else None})
            finally:
                for pc in active:assert r.command(f'z0,{pc:x},2')=='OK'
                release_watches([g])
        assert all(x==results[0]for x in results[1:]),name
        records.append({'function':name,'actual_C_alias_provider_calls':2,'all_old_CPU_bodies_guarded_on_C_guests':True,'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
    return {'result':'PASS','cases':records,'per_function':dict(collections.Counter(x['function']for x in records)),'legacy_and_semantic_alias_clients':True}


