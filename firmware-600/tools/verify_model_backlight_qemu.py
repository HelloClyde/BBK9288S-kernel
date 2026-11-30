"""Verify native 9288S 0/1 and TSW600 0/1/2, including real UI toggle blocks.

Executes native C33 instructions and MMIO in QEMU, without NAND. This does
not measure physical brightness or prove real-device cold/warm startup.
"""
import hashlib,json,os,socket,struct,subprocess,time
from pathlib import Path
import config
from model_fixture import inject_loader
from build_sd_candidate import BUILD_DIR,CANDIDATE_NAME,NATIVE_NAME,STATE,BASE
from patch_firmware import validate_knl
from test_sd_candidate_qemu import TestRemote,RET

ROOT=Path(__file__).resolve().parents[1]
REGS=(0x300f46,0x300f47,0x300021,0x300049,0x402d9,0x402da)

class Guest:
    def __init__(self,kernel):
        self.kernel=kernel
        with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
        env=dict(os.environ);env['PATH']=str(config.QEMU.parent)+os.pathsep+env.get('PATH','')
        self.log=(kernel.parent/(kernel.stem+'-model-qemu.log')).open('w')
        self.q=subprocess.Popen([str(config.QEMU),'-M','bbk9288s','-kernel',str(kernel),'-S',
            '-display','none','-serial','none','-monitor','none','-gdb',f'tcp:127.0.0.1:{port}'],
            env=env,stdout=subprocess.DEVNULL,stderr=self.log,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        self.r=None
        try:
            for _ in range(100):
                try:self.r=TestRemote(port);break
                except ConnectionRefusedError:
                    if self.q.poll() is not None:raise RuntimeError('QEMU exited')
                    time.sleep(.05)
            if self.r is None:raise RuntimeError('QEMU timeout')
            self.r.write(RET,bytes.fromhex('4006'))
        except BaseException:self.close();raise
    def close(self):
        if self.r:self.r.sock.close()
        if self.q.poll() is None:self.q.terminate()
        self.q.wait(timeout=10);self.log.close()
    def call(self,entry,args=(),stop=None,handlers=None):
        kw={'handlers':handlers}
        if stop is not None:kw['stop']=stop
        return self.r.invoke4(entry,args,**kw)[0]
    def seed(self,value):
        for address in REGS:self.r.write(address,bytes([value]))
    def pins(self):return {hex(a):self.r.read(a)[0] for a in REGS}

def main():
    native=ROOT/'build/native-9288s'/(NATIVE_NAME+'.bin')
    candidate=BUILD_DIR/(CANDIDATE_NAME+'.bin')
    m=json.loads(candidate.with_suffix('.json').read_text());syms={k:int(v,16)for k,v in m['symbols'].items()}
    for image in (native,candidate):validate_knl(image.read_bytes())
    assert native.read_bytes()==config.SOURCE.read_bytes(),'native profile must preserve the original image'
    checks=[];guests=[]
    try:
        n=Guest(native);guests.append(n)
        c=Guest(candidate);guests.append(c)
        # Copy the reference into this test directory so diagnostics cannot
        # write into the original firmware input folder.
        donor=BUILD_DIR/'reference-600-model.bin';donor.write_bytes(config.DONOR.read_bytes())
        d=Guest(donor);guests.append(d)
        inject_loader(c.r)
        c.call(int(m['bootstrap'],16),stop=0x0200468a)
        assert c.r.read(STATE,556)==bytes(556)
        notified=[]
        for address in (0x2038024,):assert c.r.command(f'Z0,{address:x},2')=='OK'
        c.r.write(0x2380668,struct.pack('<I',0x1234))
        def notify(reg):
            assert reg[6:10]==[0x1234,0x839,0,0],reg[6:10]
            notified.append(tuple(reg[6:10]));return 0
        handlers={0x2038024:notify}
        for seed in (0,255,85,170):
            n.seed(seed);n.call(0x2008412)
            assert n.r.read(0x300f46)[0]==seed and n.r.read(0x300f47)[0]==seed
            for mode in (1,0,1,0):
                n.call(0x2008428,(mode,))
                assert bool(n.r.read(0x402d9)[0]&8)==(mode==0)
                assert n.call(0x200844a)==mode
                assert n.r.read(0x300f46)[0]==seed and n.r.read(0x300f47)[0]==seed
                checks.append({'target':'9288s','seed':seed,'mode':mode,'pins':n.pins()})
            n.r.write(0x23800b2,b'\0');n.call(0x2008428,(0,))
            for expected in (1,0,1,0):
                n.call(0x2008832,stop=0x200885c)
                assert n.call(0x200844a)==expected
                checks.append({'target':'9288s','native_key_cycle':expected})
            c.seed(seed);d.seed(seed)
            c.call(0x2008412);d.call(0x200a26e)
            assert c.pins()==d.pins(),(c.pins(),d.pins())
            checks.append({'target':'tsw600','seed':seed,'init_matches_stock_600':True})
            for mode in (0,1,2,0,2,1,255,256):
                c.call(0x2008428,(mode,));d.call(0x200a2a0,(mode,))
                assert c.pins()==d.pins(),(mode,c.pins(),d.pins())
                expected=0 if mode&255==0 else 1 if mode&255==1 else 2
                assert c.call(syms['light_level'])==expected
                assert c.call(0x200844a)==int(expected!=0)
                checks.append({'target':'tsw600','seed':seed,'set':mode,'level':expected,'matches_stock_600':True})
        # Execute every actual patched key/menu/status-bar block, rather than
        # testing the helper alone. Break at the original block's continuation.
        for start,end,name in m['light_cycle_blocks']:
            if name=='light_timeout':continue
            start=int(start,16);end=int(end,16)
            c.call(0x2008428,(0,))
            before=len(notified)
            for expected in (1,2,0,1,2,0):
                c.call(start,stop=end,handlers=handlers)
                assert c.call(syms['light_level'])==expected
                assert struct.unpack('<I',c.r.read(0x2380768,4))[0]==expected
                assert c.r.read(0x23800b2)[0]==expected
                checks.append({'target':'tsw600','UI_block':hex(start),'level':expected})
            assert len(notified)-before==(0 if name=='light_cycle' else 6)
        c.call(syms['light_display'],(2,),handlers=handlers)
        c.call(0x2008924,stop=0x2008946,handlers=handlers)
        assert c.call(syms['light_level'])==0
        c.call(syms['light_display'],(1,),handlers=handlers)
        assert c.call(syms['light_level'])==2,'wake lost the saved second on level'
        assert c.call(0x200844a)==1
        checks.append({'target':'tsw600','timeout_and_boolean_wake':'2 -> 0 -> 2'})
        before=c.pins();count=len(notified)
        c.call(syms['light_display'],(3,),handlers=handlers)
        assert c.pins()==before and len(notified)==count
        checks.append({'target':'tsw600','invalid_display_level':'ignored'})
        report={'scope':__doc__,'kernel_sha256':m['output_sha256'],
            'native_kernel_sha256':hashlib.sha256(native.read_bytes()).hexdigest(),
            'donor_sha256':hashlib.sha256(config.DONOR.read_bytes()).hexdigest(),
            'qemu_sha256':hashlib.sha256(config.QEMU.read_bytes()).hexdigest(),
            'fixtures':'GUI message delivery is intercepted; pins are QEMU MMIO; no physical brightness measurement',
            'cases':checks}
        (BUILD_DIR/'model-backlight-validation.json').write_text(json.dumps(report,indent=2)+'\n')
        print(f'PASS {len(checks)} model/backlight operations; 9288S two states, 600 three states and UI/timeout/wake')
    finally:
        for guest in reversed(guests):guest.close()

if __name__=='__main__':main()
