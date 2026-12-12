"""Observe actual pin writes and real delay calls in original/C/moved code.

The GPIO storage is initialized before a normal call. A GDB data watchpoint
observes each real write after it executes; no function result is modeled.
Cycle timing, interrupt concurrency and physical LCD behavior are separate.
"""
import collections,json,os,struct
import messagebox_integration_harness as D
from test_c_recovery import STACK,STOP
from timeout_observer import install
from launcher_flow_oracle_common import REQUIRED_GUEST_QEMU_ARGS

PORT=0x300f42
NAMES=('native_lcd_BrightnessDelay','native_lcd_WriteBrightnessByte',
       'native_lcd_SetBrightness','native_gui_SetBrightness')

def protocol(value,initial):
    events=[];byte=initial
    def write(v):
        nonlocal byte
        byte=v&255;events.append(['write',byte])
    def delay(n):events.append(['delay',n])
    write(byte&~4);write(byte&~2);delay(50)
    for bit in range(7,-1,-1):
        write((byte|8)if value&(1<<bit)else(byte&~8))
        write(byte&~4);delay(50);write(byte|4);delay(50)
    write(byte&~4);delay(50);write(byte|2);delay(100);write(byte&~2);delay(100)
    return events,bytes((0x5a,byte,0xa5))

def vectors():
    cases=[]
    for name in NAMES[1:]:
        for value in range(256):
            cases.append(dict(function=name,value=value,initial=(value*73+19)&255))
    for value in (0x100,0x101,0x1ff,0xffff,0x80000000,0x800000ff,0x7fffffff,0xffffffff):
        for initial in (0,1,2,4,8,0x55,0xaa,0xff):
            cases.append(dict(function=NAMES[1],value=value,initial=initial))
    # Bound actual execution; signed-looking words also test unsigned wrap.
    for units in (0,1,2,49,50,51,100,255,1024,0x80000000,0x80000001,0x80000032):
        assert (units*50)&0xffffffff<=51200
        cases.append(dict(function=NAMES[0],value=units,initial=0xa5))
    return cases

def call(g,n,c,out,index,serial):
    r=g.remote;address=n[c['function']]
    v=[0x13579bdf^i*0x01010101 for i in range(21)]
    v[6]=c['value'];v[15]=0;v[16]=address;v[17]=0;v[18]=STACK
    r.write(STACK,struct.pack('<I',STOP));r.setregs(v)
    response=r.command('c');events=[];entries=[];delay_returns=[];pending={};owned=set()
    while True:
        assert response.startswith(('T05','S05')),response
        regs=r.regs();pc=regs[16]
        was_return=pc in pending
        if was_return:
            records=pending.pop(pc)
            for record in records:
                assert regs[18]==record['SP']+4
                if record['name']==NAMES[0]:delay_returns.append(record['argument'])
            if pc in owned:
                assert r.command(f'z0,{pc:x},2')=='OK';owned.remove(pc)
        if 'watch:'in response:
            assert 'watch:300f42;'in response,response
            events.append(['write',r.read(PORT,1)[0]])
        if pc==STOP:break
        if pc in {n[name]for name in NAMES}:
            name=next(name for name in NAMES if n[name]==pc)
            ret=struct.unpack('<I',r.read(regs[18],4))[0]
            rec=dict(name=name,SP=regs[18],argument=regs[6])
            entries.append(rec);pending.setdefault(ret,[]).append(rec)
            if name==NAMES[0]:events.append(['delay',regs[6]])
            if ret!=STOP and ret not in {n[name]for name in NAMES}and ret not in owned:
                assert r.command(f'Z0,{ret:x},2')=='OK';owned.add(ret)
            assert r.command(f'z0,{pc:x},2')=='OK'
            response=r.command('s');assert response.startswith(('T05','S05')),response
            assert r.command(f'Z0,{pc:x},2')=='OK'
            after=r.regs()[16]
            if 'watch:'in response or after in {n[name]for name in NAMES}or after in pending or after==STOP:
                continue
        else:
            # The only other owned stops are real return PCs and data writes.
            assert 'watch:'in response or was_return,('unexpected old entry/CPU stop',hex(pc),index,serial)
        response=r.command('c')
    assert not pending and not owned
    assert regs[:4]==v[:4]and regs[15]==0 and regs[18]==STACK+4,'callee-save/SP'
    assert delay_returns==[e[1]for e in events if e[0]=='delay']
    return dict(events=events,port_and_sentinels=r.read(PORT-1,3).hex(),
        entries=dict(collections.Counter(e['name']for e in entries))),entries

def exercise(gs,ns,out,spec):
    cases=vectors();limit=int(os.environ.get('BBK_BRIGHTNESS_LIMIT','0'))
    if limit:cases=cases[:limit]
    (out/'input-vectors.json').write_text(json.dumps(cases,indent=2)+'\n')
    all_values=[]
    for index,g in enumerate(gs):
        r=g.remote;owned=set();values=[];traces=[];serial=-1
        observer=install(g,out/'timeout-state',str(index),implementation=index,context=lambda:dict(case=serial))
        try:
            for name in NAMES:
                pc=ns[index][name];assert r.command(f'Z0,{pc:x},2')=='OK';owned.add(pc)
            for pc in (0x14,0x74,0x1584):assert r.command(f'Z0,{pc:x},2')=='OK';owned.add(pc)
            assert r.command(f'Z2,{PORT:x},1')=='OK'
            for serial,c in enumerate(cases):
                r.write(PORT-1,bytes((0x5a,c['initial'],0xa5)))
                assert r.read(PORT-1,3)==bytes((0x5a,c['initial'],0xa5))
                value,trace=call(g,ns[index],c,out,index,serial)
                if c['function']==NAMES[0]:
                    expected=[['delay',c['value']]];final=bytes((0x5a,c['initial'],0xa5))
                else:expected,final=protocol(c['value'],c['initial'])
                if value['events']!=expected or value['port_and_sentinels']!=final.hex():
                    (out/'first-protocol-difference.json').write_text(json.dumps(dict(implementation=index,case=serial,input=c,actual=value,expected=expected,expected_port=final.hex()),indent=2)+'\n')
                    raise AssertionError('actual write/delay protocol differs from independent reference')
                values.append(value);traces.append(trace)
                if (serial+1)%100==0:print('BRIGHTNESS',index,serial+1,'PASS',flush=True)
            all_values.append(values)
        finally:
            (out/('implementation-'+str(index)+'.json')).write_text(json.dumps(values,indent=2)+'\n')
            (out/('entries-'+str(index)+'.json')).write_text(json.dumps(traces,indent=2)+'\n')
            assert r.command(f'z2,{PORT:x},1')=='OK'
            for pc in owned:assert r.command(f'z0,{pc:x},2')=='OK'
            observer.close()
    assert all_values[0]==all_values[1]==all_values[2]
    report=dict(result='PASS_BRIGHTNESS4_REAL_WRITES_DELAYS_ORIGINAL_C_MOVED',case_count=len(cases),
        per_function=dict(collections.Counter(c['function']for c in cases)),
        every_byte_and_initial_port_byte=not bool(limit),full_cartesian_byte_port_matrix=False,
        independent_protocol_reference=True,write_watchpoint_observes_actual_store=True,
        delay_body_returns_observed=True,original_bodies_guarded_in_C_runs=True,
        physical_IO_and_cycle_timing_verified=False,whole_system_C_complete=False)
    (out/'brightness-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    return [dict(input=c,result=v)for c,v in zip(cases,all_values[0])]

if __name__=='__main__':
    D.exercise=exercise
    D.main(guest_options={'qemu_args':REQUIRED_GUEST_QEMU_ARGS})
