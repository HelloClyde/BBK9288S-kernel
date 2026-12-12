"""Differentially execute original and C functions with the same inputs.

Private stopped QEMU guests, no NAND, USB host, physical device or ROM
patching. Compare observable RAM/MMIO bytes and defined return values, and
check callee-saved registers/SP. Malformed CBW quirks are deliberately tested.
"""
from pathlib import Path
import argparse,collections,gzip,hashlib,json,os,random,socket,struct,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from rsp_transport import TestRemote
import config
STOP=0x27ff040;STACK=0x27fe000

class Guest:
    def __init__(self,kernel,out,name,*,qemu_args=()):
        with socket.socket()as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
        env=dict(os.environ);env['PATH']=str(config.QEMU.parent)+os.pathsep+env.get('PATH','')
        self.log=(out/(name+'.log')).open('w');self.remote=None;self.process=None
        try:self._connect(kernel,port,env,qemu_args)
        except BaseException as error:
            try:self.close()
            except BaseException as cleanup_error:error.add_note('guest construction cleanup: '+repr(cleanup_error))
            raise
    def _connect(self,kernel,port,env,qemu_args):
        self.process=subprocess.Popen([str(config.QEMU),'-M','bbk9288s','-kernel',str(kernel.resolve()),'-S',
            '-display','none','-monitor','none','-serial','none',*qemu_args,'-gdb',f'tcp:127.0.0.1:{port}'],
            stdout=subprocess.DEVNULL,stderr=self.log,env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        deadline=time.monotonic()+10
        while True:
            try:self.remote=TestRemote(port);break
            except ConnectionRefusedError:
                if self.process.poll()is not None or time.monotonic()>deadline:raise
                time.sleep(.05)
        assert self.remote.command(f'Z0,{STOP:x},2')=='OK'
    def invoke(self,address,arg=0):
        r=self.remote;v=[0x13579bdf^i*0x01010101 for i in range(21)]
        v[6]=arg;v[15]=0;v[16]=address;v[17]=0;v[18]=STACK
        r.write(STACK,struct.pack('<I',STOP));r.setregs(v)
        response=r.command('c');assert response.startswith(('T05','S05')),response
        after=r.regs();assert after[16]==STOP,list(map(hex,after))
        assert after[:4]==v[:4]and after[15]==0 and after[18]==STACK+4,'native ABI preserved registers/SP violated'
        return after[4]
    def close(self):
        # A broken remote must not prevent reaping this Guest's own Popen.
        errors=[]
        try:
            if self.remote is not None:self.remote.sock.close()
        except BaseException as error:errors.append({'kind':'socket','error':repr(error)})
        process=self.process
        if process is not None:
            try:
                if process.poll()is None:process.terminate()
            except BaseException as error:errors.append({'kind':'terminate','error':repr(error)})
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                # Use only the subprocess handle created by this Guest.
                try:process.kill()
                except BaseException as error:errors.append({'kind':'kill','error':repr(error)})
                try:process.wait(timeout=10)
                except BaseException as error:errors.append({'kind':'wait-after-kill','error':repr(error)})
            except BaseException as error:errors.append({'kind':'wait','error':repr(error)})
        try:self.log.close()
        except BaseException as error:errors.append({'kind':'log','error':repr(error)})
        if errors:raise RuntimeError('guest close errors: '+repr(errors))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--kernel',type=Path,default=ROOT/'firmware-rebuild/build/c-recovery/kernel-9288s-subsystems-rebuilt.bin')
    p.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/c-differential');a=p.parse_args()
    # The separately linked RAM image contains only the recovered functions.
    from link_c_module import build as link_probe
    moved=link_probe(a.out.resolve()/'relocated');moved_names={n:int(v,16)for n,v in moved['symbols'].items()}
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    spec=json.loads((ROOT/'firmware-rebuild/profiles/c-recovery-9288s.json').read_text())
    names={f['name']:int(f['start'],16)for f in spec['functions']};returns={f['name']:f['return']for f in spec['functions']}
    guests=[];records=[];counts=collections.Counter();rng=random.Random(9288600)
    try:
        for image,name in ((config.SOURCE,'original'),(a.kernel,'C'),(config.SOURCE,'relocated-C')):
            guests.append(Guest(image,out,name))
        guests[2].remote.write(int(moved['address'],16),(out/'relocated/C-probe.bin').read_bytes())
        def case(name,label,writes,regions,arg=0):
            results=[]
            for index,guest in enumerate(guests):
                for at,raw in writes:guest.remote.write(at,raw)
                value=guest.invoke(moved_names[name]if index==2 else names[name],arg)
                memory=[guest.remote.read(at,size).hex()for at,size in regions]
                results.append({'memory':memory,'return':value if returns[name]!='void'else None})
            if any(result!=results[0]for result in results[1:]):
                (out/'first-difference.json').write_text(json.dumps({'name':name,'label':label,'arg':hex(arg),
                    'writes':[(hex(at),raw.hex())for at,raw in writes],'regions':regions,'results':results},indent=2)+'\n')
                raise AssertionError(f'{name}: {label}; see first-difference.json')
            counts[name]+=1;digest=hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()
            records.append({'name':name,'case':label,'result_sha256':digest})
            if len(records)%200==0:print(f'Differential cases passed: {len(records)}',flush=True)
        for port in range(256):
            writes=[(0x402d8,bytes([0x5a,port,0xa5]))]
            case('native_backlight_get',f'port-{port}',writes,[(0x402d8,3)])
            for arg in [0,1,2,255,256,257,65536,0xffffffff]:
                case('native_backlight_set',f'port-{port}-arg-{arg}',writes,[(0x402d8,3)],arg)
        setup=bytes([0xa1,0xfe,0,0,0,0,1,0]);initial=bytes(rng.getrandbits(8)for _ in range(128))
        def maxlun(label,request=setup,cfg=2,interface=0):
            raw=bytearray(initial);raw[0x54]=cfg;raw[0x69]=interface
            case('native_usb_get_max_lun',label,[(0x2308c00,raw),(0x1000030,request)],[(0x2308c00,128),(0x1000030,8)])
        for value in range(256):
            request=bytearray(setup);request[0]=value;maxlun(f'request-type-{value}',request)
            maxlun(f'configuration-{value}',cfg=value);maxlun(f'interface-{value}',interface=value)
        for index in range(1,8):
            for value in [0,1,2,31,32,127,128,255]:
                request=bytearray(setup);request[index]=value;maxlun(f'setup-byte-{index}-{value}',request)
        ram=bytes(rng.getrandbits(8)for _ in range(768));state=bytes(rng.getrandbits(8)for _ in range(128))
        def cbw(label,signature=b'USBC',size=0x12345678,flags=0x80,lun=0,length=16,stall=0x25):
            raw=bytearray(ram)
            header=struct.pack('<4sIIBBB',signature,0x87654321,size,flags,lun,length)
            raw[0x18c:0x18c+15]=header
            case('native_usb_decode_cbw',label,[(0x2308c00,raw),(0x2318dc0,state),(0x1000025,bytes([stall]))],
                [(0x2308c00,768),(0x2318dc0,128),(0x1000025,1)])
        for value in range(256):
            cbw(f'cdb-length-{value}',length=value)
            cbw(f'direction-flags-{value}',flags=value)
            cbw(f'lun-{value}',lun=value)
        for index in range(4):
            for value in [0,1,2,31,32,127,128,255]:
                signature=bytearray(b'USBC');signature[index]=value;cbw(f'signature-{index}-{value}',signature=signature)
        for size in [0,1,255,256,65535,65536,0x7fffffff,0x80000000,0xffffffff]:cbw(f'transfer-{size}',size=size)
        for index in range(96):
            cbw(f'mixed-{index}',size=rng.getrandbits(32),flags=rng.randrange(256),lun=rng.choice([0,0,1,255]),
                length=rng.randrange(256),stall=rng.randrange(256))
        with gzip.open(out/'cases.json.gz','wt',encoding='utf-8')as f:json.dump(records,f)
        report={'result':'PASS','cases':len(records),'per_function':dict(counts),
            'reference_sha256':hashlib.sha256(config.SOURCE.read_bytes()).hexdigest(),
            'C_kernel_sha256':hashlib.sha256(a.kernel.read_bytes()).hexdigest(),'seed':9288600,
            'observable_memory_equal':True,'defined_returns_equal':True,'callee_saved_registers_and_SP_preserved':True,
            'malformed_CBW_raw_length_quirk_preserved':True,'physical_device':False,'NAND_opened':False,
            'relocated_C_functions_equal':True,'relocation_probe':moved,
            'scope':__doc__}
        (out/'C-differential-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
        print(json.dumps(report,indent=2))
    finally:
        from guest_cleanup import cleanup_resources,finish_cleanup
        primary_error=sys.exc_info()[1]
        finish_cleanup(cleanup_resources(guests=guests),primary_error)
if __name__=='__main__':main()
