"""C33 native RTC and all seven automatic idle consumers, with VBUS fixture.

QEMU's USB status byte is seeded to model cable power; no real USB wire or
physical charger is simulated. Native countdown/consumer instructions run.
"""
import hashlib,json,struct
from build_sd_candidate import BUILD_DIR,CANDIDATE_NAME
from verify_model_backlight_qemu import Guest
from verify_backlight_qemu import STACK


def main():
    image=BUILD_DIR/(CANDIDATE_NAME+'.bin');meta=json.loads(image.with_suffix('.json').read_text())
    syms={k:int(v,16)for k,v in meta['symbols'].items()};g=Guest(image);r=g.r;cases=[]
    try:
        g.call(int(meta['bootstrap'],16),stop=0x200468a)
        r.write(0x40270,bytes(16));r.write(0x402a0,bytes(8))
        def put(a,v):r.write(a,struct.pack('<I',v))
        def timers():return list(r.read(0x2380001,8))
        def tick():g.call(0x2004a9c,stop=0x2004baa)
        settings=(0x22f8569,0x22f856a,0x22f8554);ticks=0
        for saved in ((3,5,7),(0,0,0),(255,1,60)):
            for a,v in zip(settings,saved):r.write(a,bytes([v]))
            for debug in (0,2):
                put(syms['debug_state'],debug)
                for vbus in (0,0x7f,0x80,0xff):
                    for msc in (0,2):
                        r.write(0x1000022,bytes([vbus]));put(0x2308c08,msc)
                        active=bool(vbus&0x80 or msc)
                        r.write(0x2380001,bytes([2,0,2,0,2,0,2,0]))
                        for _ in range(5 if active else 1):tick();ticks+=1
                        expected=[1,0,saved[0],0,saved[1],0,saved[2],0]if active else[1,0,1,0,1,0,1 if saved[2]else 2,0]
                        assert timers()==expected,(debug,vbus,msc,saved,timers())
                        assert tuple(r.read(a,1)[0]for a in settings)==saved
                        cases.append({'debug_state':debug,'usb_status':vbus,'msc':msc,'settings':saved,'idle_paused':active})
        # Independent backlight option: native RTC still counts down, while
        # every standby/sleep consumer continues to suppress automatic sleep.
        light_option_cases=0
        put(syms['runtime_usb_light'],0)
        for a in settings:r.write(a,b'\2')
        for debug in (0,2):
            put(syms['debug_state'],debug)
            for vbus,msc in ((0x80,0),(0,2),(0x80,2)):
                r.write(0x1000022,bytes([vbus]));put(0x2308c08,msc)
                r.write(0x2380001,bytes([2,0,2,0,2,0,2,0]))
                for _ in range(6):
                    tick();ticks+=1
                    assert g.call(syms['usb_idle_standby'])==0
                    assert g.call(syms['usb_idle_sleep'])==0
                assert timers()[2:6]==[2,0,2,0] and timers()[7]==1,timers()
                assert g.call(syms['usb_idle_backlight'])==1
                assert timers()[6:]==[2,1],timers()
                light_option_cases+=1
        put(syms['runtime_usb_light'],1)
        for a,v in zip(settings,(255,1,60)):r.write(a,bytes([v]))
        # Power only, no Debug or enumeration; exceed every byte timer range.
        put(syms['debug_state'],0);put(0x2308c08,0);r.write(0x1000022,b'\x80')
        for _ in range(600):tick();ticks+=1
        assert timers()==[1,0,255,0,1,0,60,0]
        # Insert power after expiry, before GUI/keyboard/sleep consumes it.
        # Verify every load gate preserves live registers, SP and accumulator.
        consumers=meta['usb_modes']['idle_inhibition']['consumers'];guards=0
        for a in settings:r.write(a,b'\2')
        for vbus in (0,0x80):
            r.write(0x1000022,bytes([vbus]));put(0x2308c08,0)
            for flag,addresses in consumers.items():
                for address in addresses:
                    entry=int(address,16);r.write(0x2380001,bytes([1,0x55,0,1,0,1,0,1]))
                    initial=[0x11220000+i for i in range(21)]
                    initial[15:19]=[0,entry,0,STACK]
                    r.setregs(initial);assert r.command(f'Z0,{entry+6:x},2')=='OK'
                    assert r.command('c').startswith(('T05','S05'))
                    actual=r.regs();assert actual[16]==entry+6
                    assert actual[4]==(0 if vbus else 1),(address,actual)
                    for i in list(range(4))+list(range(5,16))+[18,19,20]:
                        assert actual[i]==initial[i],(address,i,hex(actual[i]),hex(initial[i]))
                    assert r.command(f'z0,{entry+6:x},2')=='OK'
                    if vbus:assert timers()==[1,0x55,2,0,2,0,2,0],timers()
                    guards+=1
        # Unplug while Debug is still running: no sticky software hold.
        put(syms['debug_state'],2);r.write(0x1000022,b'\x80');tick()
        assert timers()==[1,0,2,0,2,0,2,0]
        r.write(0x1000022,b'\0');tick();assert timers()==[0,0,1,0,1,0,1,0]
        tick();assert timers()==[1,1,0,0,0,0,0,0]
        tick();assert timers()==[0,1,2,1,2,1,2,1]
        assert tuple(r.read(a,1)[0]for a in settings)==(2,2,2)
        report={'scope':__doc__,'kernel_sha256':hashlib.sha256(image.read_bytes()).hexdigest(),
                'cases':cases,'native_RTC_ticks':ticks+4,'consumer_cases':guards,'independent_backlight_off_cases':light_option_cases,
                'live_registers_preserved':True,'unplug_while_debug_running_restores_timers':True,
                'battery_flag_preserved_at_consumers':True,'settings_unchanged':True,'physical_device':False}
        (BUILD_DIR/'debug-idle-qemu-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
        print(f'PASS VBUS/MSC/Debug matrix: {len(cases)} cases, {guards} pending-timeout/register checks, unplug restoration')
    finally:g.close()


if __name__=='__main__':main()
