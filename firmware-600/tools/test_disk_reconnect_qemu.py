"""Exercise the actual built-in disk entry, including its delayed readiness call.

Production MSC pause/reset/IRQ restoration and native MSC/BOT reset execute.
FIFO setup, disk clock hardware guard, ROS locks/suspend/resume, elapsed delay and storage readiness use
fixtures. No USB host enumeration or physical reconnect is claimed.
"""
import argparse,hashlib,json,struct
from build_sd_candidate import BUILD_DIR,CANDIDATE_NAME,encode_imm
from verify_model_backlight_qemu import Guest
from model_fixture import inject_loader


def main():
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--kernel',type=Path,default=BUILD_DIR/(CANDIDATE_NAME+'.bin'))
    p.add_argument('--expect-old',action='store_true',help='Record the alpha.5 retained-state regression')
    a=p.parse_args();m=json.loads(a.kernel.with_suffix('.json').read_text())
    s={k:int(v,16)for k,v in m['symbols'].items()};records=[]
    for board in ('9288s','tsw600'):
        g=Guest(a.kernel);r=g.r
        try:
            if board=='tsw600':inject_loader(r)
            g.call(int(m['bootstrap'],16),stop=0x200468a);g.call(0x2004772)
            r.write(0x40270,bytes(16));r.write(0x402a0,bytes(8))
            def put(addr,value):r.write(addr,struct.pack('<I',value))
            def get(addr):return struct.unpack('<I',r.read(addr,4))[0]
            base=0x27d0000;put(0x22523f8,base);put(0x2319df8,base+72)
            r.write(0x2319e00,bytes(4))
            prepared=s.get('usb_disk_prepare');task=base+3*72
            put(task+24,0x20832bc);put(task+20,0x2292280);r.write(task+61,b'\6')
            delays=[];locked=[0];suspends=[];time_result=[0];wakes=[];wake_result=[0]
            def lock(_):locked[0]+=1;assert locked[0]==1;return 0
            def unlock(_):locked[0]-=1;assert locked[0]==0;return 0
            def suspend(reg):
                assert locked[0]==1 and reg[6]==3
                r.write(task+63,bytes([r.read(task+63)[0]|8]));suspends.append(1);return 0
            def delay(_):
                assert locked[0]==0 and r.read(task+63)[0]&8
                assert not r.read(0x402a6)[0]&0x40
                assert get(0x2308c08)==get(0x2308c50)==0
                delays.append(1);return time_result[0]
            def wake(reg):
                assert locked[0]==1 and reg[6:8]==[2,1]
                assert get(0x23918d8)==0 and r.read(task+63)[0]&8
                wakes.append(1)
                if not wake_result[0]:r.write(task+63,bytes([r.read(task+63)[0]&~4]))
                return wake_result[0]
            resumes=[];readiness=[1]
            clock_stage=[0];clock_fail_stage=[0];fifo_calls=[0]
            def fifo(_):fifo_calls[0]+=1;return 0
            def clock(_):
                assert not locked[0] and r.read(task+63)[0]&8
                assert not r.read(0x402a6)[0]&0x40
                clock_stage[0]+=1
                assert fifo_calls[0]==clock_stage[0]-1,'clock setup not on both sides of native init'
                return -34 if clock_stage[0]==clock_fail_stage[0] else 0
            handlers={0x208897e:lambda _:0,0x2067f9a:lambda _:readiness[0],
                      0x20927de:lock,0x2092808:unlock,0x2093d90:suspend,
                      0x209252a:wake,
                      0x2083a5e:fifo,0x202a60a:lambda _:0}
            if prepared:handlers[s['d88_usb_detach_delay']]=delay
            if 'usb_platform_disk_clock'in s:handlers[s['usb_platform_disk_clock']]=clock
            def resume(reg):
                assert reg[6]==3
                if locked[0]:r.write(task+63,bytes([r.read(task+63)[0]&~8]))
                else:resumes.append((get(0x2308c08),get(0x2308c50)))
                return 0
            handlers[0x2093e02]=resume
            for addr in handlers:assert r.command(f'Z0,{addr:x},2')=='OK'
            def enter(stop):
                clock_stage[0]=0;fifo_calls[0]=0
                return r.invoke4(0x2043408,stop=stop,handlers=handlers,psr=0x10)[0]
            cold_cases=0
            if 'usb_disk_cold_starts'in s:
                # A true cold task is ready+suspended, with no old MSC state.
                # Prove no controller init, clock guard, event wake or IRQ
                # modification is added before the original first resume.
                r.write(task+63,b'\x0b');r.write(0x402a6,b'\x48')
                cold_irq=r.read(0x402a6)
                enter(0x2043452)
                assert get(s['usb_disk_cold_starts'])==get(s['usb_disk_prepares'])==1
                assert not delays and not wakes and clock_stage[0]==fifo_calls[0]==0
                assert r.read(0x402a6)==cold_irq
                cold_cases=1
                records.append({'model':board,'cold_first_entry':'boot controller preserved; native resume only'})
            for cycle in range(10):
                r.write(task+63,bytes([0xb if cycle%2 else 7]))
                r.write(0x402a6,bytes([0x08|(0x40 if cycle%3 else 0)]))
                initial_irq=r.read(0x402a6)[0]
                put(0x2308c08,1);put(0x2308c50,1);r.write(0x2268201,b'\1')
                put(0x23918d8,1)
                enter(0x2043452)
                expected=(1,1)if a.expect_old else (0,0)
                assert resumes[-1]==expected,('disk entry retained previous MSC session',board,cycle,resumes[-1])
                if not a.expect_old:
                    assert len(delays)==cycle+1
                    assert r.read(task+63)[0]==(0xb if cycle%2 else 3)
                    assert r.read(0x402a6)[0]==initial_irq|0x40,(cycle,initial_irq,r.read(0x402a6)[0])
                    assert len(wakes)==cycle+1 and get(0x23918d8)==0
                    assert get(s['owner'])==0,'ordinary MSC changed CDC ownership state'
                    if 'usb_platform_disk_clock'in s:assert clock_stage[0]==2 and fifo_calls[0]==1
                records.append({'model':board,'cycle':cycle+1,'msc_at_resume':resumes[-1]})
            if a.expect_old:continue
            assert get(s['usb_disk_prepares'])==10+cold_cases
            count=len(resumes)
            readiness[0]=0;enter(0x20434f4)
            assert len(resumes)==count and get(s['usb_disk_prepares'])==10+cold_cases
            records.append({'model':board,'storage_not_ready':'no reset or task resume'})
            readiness[0]=1;put(0x2319df8,base+8*72);enter(0x20434f4)
            assert len(resumes)==count and get(s['usb_disk_error'])==(-401&0xffffffff)
            records.append({'model':board,'wrong_task':'no reset or task resume'})
            put(0x2319df8,base+72)
            time_result[0]=-204
            enter(0x20434f4)
            assert len(resumes)==count and get(s['usb_disk_error'])==(-204&0xffffffff)
            assert get(s['owner'])==0
            records.append({'model':board,'controller_prepare_failure':'native early return; no task resume'})
            time_result[0]=0;enter(0x2043452)
            assert len(resumes)==count+1 and get(s['usb_disk_error'])==0
            records.append({'model':board,'retry_after_delay_failure':'succeeds without CDC fault latch'})
            count=len(resumes);wake_result[0]=-50
            enter(0x20434f4)
            assert len(resumes)==count and get(s['usb_disk_error'])==(-50&0xffffffff)
            assert not r.read(0x402a6)[0]&0x40
            records.append({'model':board,'event_wake_failure':'no task resume or USB IRQ enable'})
            if 'usb_platform_disk_clock'in s:
                wake_result[0]=0
                for stage in (1,2):
                    clock_fail_stage[0]=stage;enter(0x20434f4)
                    assert len(resumes)==count and get(s['usb_disk_error'])==(-34&0xffffffff)
                    assert fifo_calls[0]==stage-1 and not r.read(0x402a6)[0]&0x40
                    records.append({'model':board,'clock_failure_stage':stage,'native_init_calls':fifo_calls[0],'task_resumed':False})
                clock_fail_stage[0]=0;enter(0x2043452)
                assert len(resumes)==count+1 and get(s['usb_disk_error'])==0
                records.append({'model':board,'clock_failure_retry':'two clock guards and native init; no CDC fault'})
            if 'usb_disk_window'in s:
                assert r.read(0x20433ca,6)==encode_imm(0x22f4,s['usb_disk_window'],13),'native window does not use wrapper'
                assert r.read(0x21e5ad4,13)=='9288S线路接入'.encode('gbk')
                seen=[]
                def window(reg):seen.append((tuple(reg[6:10]),r.read(0x238086c)[0]));return 0x7654
                handlers[0x20431ae]=window
                assert r.command('Z0,20431ae,2')=='OK'
                r.write(0x238086c,b'\1');r.write(0x1000022,b'\x81')
                assert r.invoke4(s['usb_disk_window'],[0x1234,0x12,1,0x8888],handlers=handlers,psr=0x10)[0]==0x7654
                assert seen[-1]==((0x1234,0x12,1,0x8888),1),'wired exit lost native protection'
                r.write(0x1000022,b'\0')
                assert r.invoke4(s['usb_disk_window'],[0x1234,0x12,1,0x8888],handlers=handlers,psr=0x10)[0]==0x7654
                assert seen[-1][1]==0,'unplugged stale connection latch blocked exit'
                r.write(0x300f20,b'\x17');r.write(0x1000020,b'\x12')
                for addr,value in [(0x21,0x41),(0x22,0x81),(0x23,0x80),(0,0x81),(1,0x20),(0x11,0xf0),(0x39,0x80),(0x3f,64),
                                   (0x3a,10),(0x3b,8),(0x38,0),(0x30,0x80),(0x31,6),(0x33,1),(0x36,18)]:r.write(0x1000000+addr,bytes([value]))
                r.invoke4(s['usb_disk_window'],[0x1234,0x144,0,0],handlers=handlers,psr=0x10)
                trace=struct.unpack('<130I',r.read(s['usb_disk_trace'],520));slot=(trace[1]-1)&3
                row=trace[2+slot*32:2+(slot+1)*32]
                assert trace[0]==2 and row[0]==5
                assert row[28:32]==(0x81808141,0x4080f020,0x1200080a,0x12010680),[hex(x)for x in row[28:32]]
                live=r.read(s['usb_disk_trace']+520,128)
                assert live==struct.pack('<32I',*row)
                r.write(0x1000022,b'\0')
                for message in (0x12,0x66):r.invoke4(s['usb_disk_window'],[0x1234,message,1,0],handlers=handlers,psr=0x10)
                assert r.read(s['usb_disk_trace']+520,128)==live,'unplug/close destroyed last wired snapshot'
                records.append({'model':board,'disk_window':'wired exit protected; unplugged exit delegated; passive EP0 snapshot decoded'})
        finally:g.close()
    report={'scope':__doc__,'kernel_sha256':hashlib.sha256(a.kernel.read_bytes()).hexdigest(),
            'expect_old':a.expect_old,'cases':records}
    name='disk-reconnect-old-regression.json'if a.expect_old else 'disk-reconnect-qemu-validation.json'
    (a.kernel.parent/name).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(f'PASS {len(records)} native disk-entry cases; {name}')


if __name__=='__main__':main()
