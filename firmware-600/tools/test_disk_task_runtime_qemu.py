"""Native ROS task3 wait/suspend/reentry regression after a full NAND boot.

VBUS detection and USB FIFO setup use fixtures. The final held-cable case
counts fresh native attach entry and returns, without host enumeration.
Disk clock hardware guard is a return-zero fixture (BCU is incomplete).
Native task3, event flags, suspend/resume, GUI, ROS clocks and disk preparation run.
"""
import hashlib,json,struct,time
from patch_firmware import load,words


def exercise(r,qmp,out,kernel,expect_stall=False,expect_suspend_stall=False):
    meta=json.loads(kernel.with_suffix('.json').read_text())
    s={k:int(v,16)for k,v in meta['symbols'].items()}
    def word(a):return struct.unpack('<I',r.read(a,4))[0]
    def put(a,v):r.write(a,struct.pack('<I',v))
    base=word(0x22523f8);task=base+3*72;counter=0x27ef100
    cable=counter+4;attaches=counter+8
    put(counter,0)
    put(cable,0);put(attaches,0)
    # The native task reaches its real no-cable event2 wait after each poll.
    detector=0x27ef200
    r.write(detector,load(4,counter)+words(0x3045,0x6015,0x3c45)+load(4,cable)+words(0x3044,0x0640))
    # Keep the adjacent native line-state detector at 02084146 intact.
    r.write(0x208413a,load(4,detector)+words(0x0684))
    r.write(0x2083a5e,words(0x6c04,0x0640))
    if 'usb_platform_disk_clock'in s:r.write(s['usb_platform_disk_clock'],words(0x6c04,0x0640))
    entry,done=0x2037a6e,0x27ef000
    initial_keyboard=r.read(0x20000a8,4);records=[]
    assert r.command(f'Z0,{done:x},2')=='OK'
    def state():return r.read(task+63,1)[0]
    def invoke(target,args=(),seconds=.25):
        assert r.command(f'Z0,{entry:x},2')=='OK'
        qmp('cont');time.sleep(.1)
        if qmp('query-status')['running']:
            qmp('send-key',{'keys':[{'type':'qcode','data':'a'}],'hold-time':80})
        time.sleep(.25);qmp('stop')
        saved=list(struct.unpack('<21I',bytes.fromhex(r.command('g'))))
        assert saved[16]==entry and word(0x2319df8)==base+72,([hex(x)for x in saved],hex(word(0x2319df8)))
        assert r.command(f'z0,{entry:x},2')=='OK'
        old=r.read(saved[18]-4,4);regs=list(saved)
        regs[16]=s[target]if isinstance(target,str)else target
        regs[18]-=4;regs[6:10]=[0]*4;regs[6:6+len(args)]=args
        put(regs[18],done)
        assert r.command('G'+struct.pack('<21I',*regs).hex())=='OK'
        qmp('cont');time.sleep(seconds);qmp('stop')
        after=struct.unpack('<21I',bytes.fromhex(r.command('g')))
        assert after[16]==done,('call did not return',target,[hex(x)for x in after])
        result=after[4]
        r.write(saved[18]-4,old)
        assert r.command('G'+struct.pack('<21I',*saved).hex())=='OK'
        qmp('cont');time.sleep(.15);qmp('stop')
        return result
    cold_first=None
    if 'usb_disk_cold_starts'in s:
        original_ready=r.read(0x2067f9a,4)
        before_misc=r.read(0x300f20,1);before_irq=r.read(0x402a6,1)
        r.write(0x2067f9a,words(0x6c14,0x0640))
        try:assert invoke('usb_disk_ready')==1
        finally:r.write(0x2067f9a,original_ready)
        assert word(s['usb_disk_cold_starts'])==1 and word(s['usb_disk_prepares'])==1
        assert state()==11 and r.read(0x300f20,1)==before_misc and r.read(0x402a6,1)==before_irq
        cold_first={'task_state':state(),'clock_and_irq_preserved':True,'native_controller_reinitialized':False,
                    'fixture':'storage-readiness check returns true; original bytes restored after call'}
    # Native boot leaves the USB task suspended. Let it run without a cable;
    # it must actually block on flag2, rather than a synthetic TCB fixture.
    assert state()&8
    assert invoke(0x2093e02,(3,))==0
    assert state()==7 and word(counter)>0,(state(),word(counter))
    for cycle in range(3):
        assert invoke(0x2093d90,(3,))==0
        assert state()==15,('expected wait+suspend',state())
        recovery=1 if cycle==1 else 0
        put(0x23918d8,recovery)
        before=word(counter)
        assert invoke('usb_disk_prepare',seconds=2.5)==0
        prepared=state()
        assert invoke(0x2093e02,(3,))==0
        progressed=word(counter)>before
        if expect_stall:
            assert not progressed and state()==7,(cycle,state(),before,word(counter))
            # Native flag2 bit0 releases the underlying wait and reaches the
            # cable detector; this is the proposed wake, not a TCB overwrite.
            assert invoke(0x209252a,(2,1))==0
            kicks=1
            if word(counter)==before:
                assert invoke(0x209252a,(2,1))==0;kicks+=1
            assert word(counter)>before and state()==7
        else:
            assert progressed and state()==7,(cycle,prepared,state(),before,word(counter))
            assert r.read(0x402a6,1)[0]&0x40,'active MSC USB IRQ is disabled'
            kicks=0
        assert r.read(0x20000a8,4)==initial_keyboard
        records.append({'cycle':cycle+1,'before_prepare':15,'after_prepare':prepared,
                        'polls_before':before,'polls_after':word(counter),
                        'old_recovery_latch':recovery,'manual_wake_calls':kicks,
                        'resume_alone_reached_detector':progressed,'final_wait_state':state()})
    # Physical alpha.8 retained 0208445a on task3's saved stack: the native
    # bus-suspend loop, not the no-cable wait tested above. Enter that loop
    # through the real task/control handler, without editing its stack/PC.
    if not expect_stall:
        for cycle in range(3 if expect_suspend_stall else 4):
            put(cable,1)
            put(0x2308c50,1);put(0x2308c08,1)
            r.write(0x2308c14,b'\0');r.write(0x2308c3c,b'\x08')
            assert invoke(0x209252a,(2,1))==0
            saved_sp=word(task+16)
            assert state()==7 and word(saved_sp+36)==0x208445a,('not native suspend wait',state(),hex(saved_sp),r.read(saved_sp,64).hex())
            assert invoke(0x2093d90,(3,))==0 and state()==15
            # Unplug is modeled only at the existing VBUS detector. Native
            # suspend/ROS/event handling remains production firmware.
            held_cable=cycle==3
            if held_cable:
                # Stop at the native attach boundary semantically: count
                # entry, lower only the detector fixture, then return. No
                # host enumeration or electrical handshake is simulated.
                r.write(0x2083518,load(5,attaches)+words(0x3054,0x6014,0x3c54,0x6c04)+load(5,cable)+words(0x3c54,0x0640))
            else:put(cable,0)
            before=word(counter)
            assert invoke('usb_disk_prepare',seconds=2.5)==0
            assert invoke(0x2093e02,(3,))==0
            progressed=word(counter)>before
            if expect_suspend_stall:
                assert not progressed and state()==7
                assert word(word(task+16)+36)==0x208445a
                # Real native VBUS-change status, then the ROS wake signal.
                r.write(0x2308c14,bytes([r.read(0x2308c14,1)[0]|0x80]))
                assert invoke(0x209252a,(2,1))==0
            else:
                assert progressed,('bus-suspend loop retained after prepare',cycle,state(),hex(word(word(task+16)+36)))
            assert word(counter)>before and state()==7
            assert word(word(task+16)+36)==0x2083438,('did not return to outer no-cable wait',hex(word(word(task+16)+36)))
            if held_cable:assert word(attaches)==1,'held cable never reached a fresh native attach'
            records.append({'bus_suspend_cycle':cycle+1,'saved_wait_return_before':'0x208445a',
                'resume_alone_reached_detector':progressed,'polls_before':before,'polls_after':word(counter),
                'manual_vbus_status_required':expect_suspend_stall,'final_wait_state':state(),
                'cable_held_during_prepare':held_cable,'fresh_attach_entries':word(attaches)if held_cable else None,
                'saved_wait_return_after':hex(word(word(task+16)+36))})
            if 'usb_disk_trace'in s:
                trace=struct.unpack('<130I',r.read(s['usb_disk_trace'],520))
                assert trace[0]in(1,2) and trace[1]>0
                entries=[trace[2+i*32:2+(i+1)*32]for i in range(4)]
                assert any(e[0]==1 and e[3]==15 and e[25]==0x208445a for e in entries),'trace lost original suspended stack'
    assert r.command(f'z0,{done:x},2')=='OK'
    report={'scope':__doc__,'kernel_sha256':hashlib.sha256(kernel.read_bytes()).hexdigest(),
            'expect_stall':expect_stall,'expect_suspend_stall':expect_suspend_stall,'cached_board':word(0x2415000+668),'cold_first_entry':cold_first,
            'fixtures':['controlled VBUS detector with poll counter','native USB FIFO setup return-zero',
                        'disk clock hardware guard return-zero when present; production sequence covered by host model',
                        'last held-cable case: count fresh native attach entry, lower detector and return'],
            'cases':records}
    (out/'disk-task-runtime-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    return report
