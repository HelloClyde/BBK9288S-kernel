"""Original USB class/BOT/SCSI routines in an isolated stopped QEMU guest.

Injects control registers and CBW RAM; no host enumeration, DMA or USB wire
is represented. No NAND, SD or physical device is opened.
"""
from pathlib import Path
import argparse,json,os,socket,struct,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from rsp_transport import TestRemote,RET
import config

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--kernel',type=Path,default=ROOT/'firmware-rebuild/build/subsystems/kernel-9288s-subsystems-rebuilt.bin')
    p.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/stage2-usb');a=p.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    meta=json.loads(a.kernel.with_suffix('.json').read_text());symbols={n:int(v,16)for n,v in meta['symbols'].items()}
    with socket.socket()as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    env=dict(os.environ);env['PATH']=str(config.QEMU.parent)+os.pathsep+env.get('PATH','')
    with (out/'qemu.log').open('w')as log:
        q=subprocess.Popen([str(config.QEMU),'-M','bbk9288s','-kernel',str(a.kernel.resolve()),'-S',
            '-display','none','-serial','none','-monitor','none','-gdb',f'tcp:127.0.0.1:{port}'],
            stdout=subprocess.DEVNULL,stderr=log,env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        r=None
        try:
            deadline=time.monotonic()+10
            while True:
                try:r=TestRemote(port);break
                except ConnectionRefusedError:
                    if q.poll()is not None or time.monotonic()>deadline:raise
                    time.sleep(.05)
            r.write(RET,bytes.fromhex('4006'));records=[]
            def call(name):
                value,io=r.invoke4(symbols[name]if isinstance(name,str)else name)
                records.append({'function':name if isinstance(name,str)else hex(name),'return':hex(value)})
                return value
            def word(at):return struct.unpack('<I',r.read(at,4))[0]
            call('native_usb_bot_init')
            # Exercise the actual class dispatcher selecting GET_MAX_LUN.
            r.write(0x1000030,b'\xa1\xfe');r.write(0x1000032,bytes(4));r.write(0x1000036,b'\1\0')
            r.write(0x2308c54,b'\2');r.write(0x2308c69,b'\0');r.write(0x2308c7c,b'\xa5')
            assert call('native_usb_class_request')==0
            assert r.read(0x2308c7c)==b'\0'and word(0x2308c6c)==0x2308c7c
            r.write(0x1000036,b'\2');r.write(0x2308c7c,b'\xa5')
            assert call('native_usb_class_request')==1 and r.read(0x2308c7c)==b'\xa5'
            cbw=0x2308d8c;cdb=bytearray(16);cdb[0]=0x12;cdb[4]=36
            def decode(signature=b'USBC',lun=0,direction=0x80,size=36):
                raw=struct.pack('<4sIIBBB',signature,0x12345678,size,direction,lun,6)+cdb
                r.write(cbw,raw);r.write(0x2308c38,b'\0');r.write(0x2308c32,b'\2\2');r.write(0x2318dec,b'\0')
                call('native_usb_decode_cbw')
            decode()
            assert word(0x2318ddc)==36 and r.read(0x2318dec)[0]&0x40
            assert r.read(0x2308dbc,6)==cdb[:6]
            assert call('native_usb_inquiry')==1
            inquiry_pointer=word(0x2318dd8);length=word(0x2318de0)
            assert length==36;inquiry=r.read(inquiry_pointer,length)
            assert inquiry[0]&31==0 and inquiry[4]==31 and inquiry[8:13]==b'BBKDI',(hex(inquiry_pointer),inquiry.hex())
            decode(lun=1);assert r.read(0x2308c32)==b'\3'and r.read(0x2308c33)==b'\3'
            decode(signature=b'BAD!');assert r.read(0x2308c32)==b'\3'and r.read(0x2308c33)==b'\3'
            report={'result':'PASS','kernel_sha256':meta['output_sha256'],'cases':[
                'native class dispatcher GET_MAX_LUN returns original LUN0 only',
                'malformed control transfer rejected without overwriting reply',
                'CBW signature/length/direction decoded into original state',
                'native SCSI INQUIRY returns original 36-byte BBKDI direct-access descriptor',
                'unsupported LUN1 and invalid CBW signature enter native stall state'],
                'inquiry':inquiry.hex(),'calls':records,'physical_device':False,
                'scope':__doc__,'transport':'QEMU MMIO/CBW fixtures; no enumeration/DMA/wire verification'}
            (out/'native-usb-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
            print(json.dumps(report,indent=2))
        finally:
            if r:r.sock.close()
            if q.poll()is None:q.terminate()
            q.wait(timeout=10)
if __name__=='__main__':main()
