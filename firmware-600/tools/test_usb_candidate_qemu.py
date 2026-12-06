"""Run real C33 BOT/SCSI hooks with synthetic sectors and USB payloads.

Control request registers and bulk payload memory are injected by GDB.
No physical USB enumeration, endpoint DMA, host driver or SD wire is tested.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import time

from build_sd_candidate import BUILD_DIR,CANDIDATE_NAME,SD_NEW,SD_START,EXT,STATE,G1_NEW,G2_NEW,RESERVE
import config
from model_fixture import inject_loader

from patch_firmware import load,words
from test_sd_candidate_qemu import TestRemote,fat16_fixture,RET,DATA

CBW=0x2308d8c;CDB=0x2308dbc;BUFFER=0x2308dcc
STATUS=0x2308c4c;SENSE=0x2308dc8;BYTES=0x2318de0


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--qemu',type=Path,default=config.QEMU)
    p.add_argument('--kernel',type=Path,default=BUILD_DIR/(CANDIDATE_NAME+'.bin'))
    a=p.parse_args();out=a.kernel.parent
    m=json.loads(a.kernel.with_suffix('.json').read_text());syms={k:int(v,16)for k,v in m['symbols'].items()}
    disk=fat16_fixture();records=[];r=None
    with socket.socket()as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    with (out/'usb-qemu.log').open('w')as log:
        env=dict(os.environ);env['PATH']=str(a.qemu.parent)+os.pathsep+env.get('PATH','')
        q=subprocess.Popen([str(a.qemu),'-M','bbk9288s','-kernel',str(a.kernel),'-S',
                            '-display','none','-serial','none','-monitor','none','-gdb',f'tcp:127.0.0.1:{port}'],
                           stdout=subprocess.DEVNULL,stderr=log,env=env,
                           creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            deadline=time.monotonic()+10
            while True:
                try:r=TestRemote(port);break
                except ConnectionRefusedError:
                    if q.poll()is not None or time.monotonic()>deadline:raise
                    time.sleep(.05)
            inject_loader(r)
            r.invoke4(int(m['bootstrap'],16),stop=0x200468a)
            r.write(RET,words(0x0640))
            for addr in (0x209331c,0x2093274):r.write(addr,words(0x6c04,0x0640))
            r.invoke4(0x2004772);r.invoke4(0x209727a,(EXT+RESERVE-1,0x26fffff))
            r.invoke4(0x2085992) # Native BOT buffers, CSW signature and reset attention.
            for addr in (SD_NEW+0x208e3a4-SD_START,0x20803f6):r.write(addr,words(0x6c04,0x0640))
            r.write(SD_NEW+0x208eafc-SD_START,load(4,len(disk)//512)+words(0xc018,0x3c64,0x6c04,0x0640))
            r.a_disk=fat16_fixture();a_before=bytes(r.a_disk)
            for addr in (SD_NEW+0x208ec20-SD_START,SD_NEW+0x208ed1e-SD_START,0x2081e62,0x2081ec0):
                assert r.command(f'Z0,{addr:x},2')=='OK'
            r.write(0x300f46,b'\0')
            def call(name,*args,handlers=None,stop=None):
                entry=syms[name]if isinstance(name,str)else name
                kw={}if stop is None else {'stop':stop}
                value,io=r.invoke4(entry,args,disk=disk,handlers=handlers,**kw)
                records.append({'call':name if isinstance(name,str)else hex(name),'return':hex(value),'io':io})
                (out/'usb-qemu-progress.json').write_text(json.dumps(records,indent=2)+'\n')
                return value
            def u32(addr):return struct.unpack('<I',r.read(addr,4))[0]
            def set32(addr,value):r.write(addr,struct.pack('<I',value))
            def sense():return r.read(SENSE,3)
            def cbw(lun,op,length=10,size=0,direction=0x80,lba=0,count=0,extra=None):
                cdb=bytearray(16);cdb[0]=op
                if op in (0x28,0x2a,0x2f):
                    struct.pack_into('>I',cdb,2,lba);struct.pack_into('>H',cdb,7,count)
                if extra:
                    for key,value in extra.items():cdb[key]=value
                raw=struct.pack('<4sIIBBB',b'USBC',0x12345678,size,direction,lun,length)+cdb
                r.write(CBW,raw);r.write(0x2308c38,b'\0');r.write(0x2308c32,b'\2\2');r.write(0x2318dec,b'\0')
                call('usb_decode_cbw')
            def ready(lun=1):
                cbw(lun,0,length=6)
                call('usb_test_ready')
                if sense()==b'\x06\x29\0':
                    cbw(lun,0,length=6);call('usb_test_ready')
                assert sense()==bytes(3),sense()
            # Real native GET_MAX_LUN validation, successful and malformed setup.
            r.write(0x1000030,b'\xa1\xfe');r.write(0x1000032,bytes(4))
            r.write(0x1000036,b'\1\0');r.write(0x2308c54,b'\2');r.write(0x2308c69,b'\0')
            assert call(0x2085db8)==0 # Real class-request dispatch selects the hooked handler.
            assert r.read(0x2308c7c)==b'\1'
            assert u32(0x2308c6c)==0x2308c7c
            r.write(0x1000036,b'\2');r.write(0x2308c7c,b'\xa5')
            assert call(0x2085db8)==1
            assert r.read(0x2308c7c)==b'\xa5'
            # Mount B and refuse host ownership while a guest handle is live.
            assert call('fs_22')==0
            set32(0x2308c00,32+16384-1) # NAND init fixture's native USB last-LBA descriptor.
            r.write(DATA,b'B:\\TEST.TXT\0rb\0')
            fd=call('fs_0',DATA,DATA+12);assert fd
            cbw(1,0,length=6);call('usb_test_ready') # first B command: unit attention
            cbw(1,0,length=6);call('usb_test_ready')
            assert sense()==b'\x02\x04\x01',sense()
            assert call('fs_1',fd)==0
            ready()
            assert u32(STATE+564)==1,'B not owned by host'
            assert call('fs_0',DATA,DATA+12)==0,'guest opened B during host ownership'
            cbw(1,0x12,length=6,size=36,extra={4:36});assert call('usb_inquiry')==1
            assert r.read(BUFFER+1)==b'\x80' and r.read(BUFFER+16,16)==b'TSW600 SD Card  '
            # B capacity is physical CSD capacity minus one, in big endian.
            cbw(1,0x25,size=8);assert call(0x20872b0)==1
            assert r.read(0x2318df0,8)==struct.pack('>II',len(disk)//512-1,512)
            cbw(1,0x25,size=8);call(0x20855a6) # Actual command table and post-dispatch data-phase setup.
            assert r.read(0x2308c36)==b'\1' and u32(BYTES)==8
            assert r.read(0x2318df0,8)==struct.pack('>II',len(disk)//512-1,512)
            # Native READ(10), including MBR/VBR and a 64KiB buffer boundary.
            for lba,count in ((0,1),(63,1),(224,2),(256,128)):
                cbw(1,0x28,size=count*512,lba=lba,count=count)
                assert call('usb_read10')==1
                assert r.read(BUFFER,count*512)==disk[lba*512:(lba+count)*512]
                assert sense()==bytes(3)
            # Native CSW formatting keeps the tag, residue and success status.
            call(0x20858d0)
            assert r.read(0x2308dac,13)==struct.pack('<4sIIB',b'USBS',0x12345678,0,0),r.read(0x2308dac,13).hex()
            # Bounds, oversized requests and zero-length READ(10).
            for lba,count in ((len(disk)//512,1),(0,129),(0xffffffff,2)):
                cbw(1,0x28,size=count*512,lba=lba,count=count)
                assert call('usb_read10')==0
                assert r.read(STATUS)==b'\1'
            cbw(1,0x28,lba=0,count=0);assert call('usb_read10')==1
            # Sense survives a command to the other LUN.
            cbw(1,0x28,size=512,lba=0xfffffffe,count=1);call('usb_read10')
            cbw(0,0x12,length=6,size=36,extra={4:36});assert call(0x2087262)==1
            cbw(1,3,length=6,size=18,extra={4:18});assert call(0x20871ce)==1
            assert r.read(0x2318df2)==b'\x05' and r.read(0x2318dfc)==b'\x21'
            # A still uses its native USB->NAND wrapper; its BPB reads unchanged.
            ready(0)
            cbw(0,0x28,size=512,lba=32,count=1);assert call('usb_read10')==1
            assert r.read(BUFFER,512)==r.a_disk[63*512:64*512]
            # Host bulk OUT is injected into the native buffer, then the actual
            # native completion callback performs the hooked SD sector write.
            def host_write(lba,payload):
                assert len(payload)%512==0
                cbw(1,0x2a,size=len(payload),direction=0,lba=lba,count=len(payload)//512)
                assert call('usb_write10')==1
                r.write(BUFFER,payload)
                call(0x2085bee)
                assert sense()==bytes(3),sense()
            data_sector=bytearray(disk[224*512:225*512]);data_sector[:12]=b'HOST USB OK!'
            host_write(224,data_sector)
            assert disk[224*512:224*512+12]==b'HOST USB OK!'
            # A host-created file crosses a FAT cluster boundary. Guest FAT
            # caches were populated before these writes and must be refreshed.
            new_data=bytes((i*17+9)&255 for i in range(700))
            fat=bytearray(disk[64*512:65*512]);struct.pack_into('<2H',fat,6,4,0xffff)
            host_write(64,fat);host_write(128,fat)
            root=bytearray(disk[192*512:193*512]);root[32:43]=b'HOST    BIN';root[43]=0x20
            struct.pack_into('<H',root,58,3);struct.pack_into('<I',root,60,len(new_data))
            host_write(192,root);host_write(225,new_data+bytes(1024-len(new_data)))
            assert bytes(r.a_disk)==a_before,'B USB writes changed A'
            # MODE SENSE(6) reflects the 600 mechanical write-protect input.
            r.write(0x300f46,b'\x08')
            cbw(1,0x1a,length=6,size=4,extra={4:4});assert call('usb_unknown')==1
            assert r.read(BUFFER,4)==b'\3\0\x80\0'
            cbw(1,0x2a,size=512,direction=0,lba=225,count=1)
            assert call('usb_write10')==0 and sense()==b'\x07\x27\0'
            r.write(0x300f46,b'\0')
            cbw(1,0x35,size=0,direction=0);assert call('usb_unknown')==1
            cbw(1,0x1e,length=6,direction=0,extra={4:1});assert call('usb_prevent_allow')==1
            cbw(1,0x1b,length=6,direction=0,extra={4:2})
            assert call('usb_start_stop')==0 and sense()==b'\x05\x53\x02'
            cbw(1,0x1e,length=6,direction=0,extra={4:0});assert call('usb_prevent_allow')==1
            # Safe host eject refreshes the filesystem caches; a guest reopen
            # sees the newly written data. A second cable session can start.
            cbw(1,0x1b,length=6,direction=0,extra={4:2});assert call('usb_start_stop')==1
            assert u32(STATE+564)==0
            r.write(DATA,b'B:\\TEST.TXT\0rb\0')
            fd=call('fs_0',DATA,DATA+12);assert fd
            assert call('fs_2',DATA+0x100,1,12,fd)==12
            assert r.read(DATA+0x100,12)==b'HOST USB OK!'
            assert call('fs_1',fd)==0
            r.write(DATA,b'B:\\HOST.BIN\0rb\0')
            fd=call('fs_0',DATA,DATA+12);assert fd
            assert call('fs_2',DATA+0x100,1,len(new_data),fd)==len(new_data)
            assert r.read(DATA+0x100,len(new_data))==new_data
            assert call('fs_1',fd)==0
            # The menu's actual USB_Init call must start a new bridge session
            # even if no cable-detach callback happened. Only FIFO hardware
            # setup is intercepted; native control/BOT state resets execute.
            fifo_setup=0x2083a5e
            assert r.command(f'Z0,{fifo_setup:x},2')=='OK'
            def menu_reenter():
                call(0x2042946,stop=0x204294c,handlers={fifo_setup:lambda _:0})
                assert u32(STATE+560)==0,'new USB session retained old LUN'
                assert u32(STATE+564)==0,'new USB session retained B ownership'
                assert u32(STATE+568)==0,'new USB session retained dirty B cache'
                assert u32(STATE+572)==0,'new USB session retained sense initialization'
                assert u32(STATE+576)==0,'new USB session retained host eject'
                assert u32(STATE+660)==0,'new USB session retained prevent-removal'
                assert r.read(STATE+588,6)==bytes(6),'old per-LUN errors survived USB_Init'
                assert u32(STATE+668)==2,'USB_Init changed the cached model'
                assert r.read(0x2268201)==b'\0' and u32(0x2308c08)==0 and u32(0x2308c50)==0
                assert sense()==bytes(3)
            menu_reenter();ready()
            for session in range(3):
                # Include failed commands, nonzero LUN, prevent-removal and
                # dirty host writes in successive menu entries without reboot.
                host_write(224,data_sector)
                cbw(1,0x1e,length=6,direction=0,extra={4:1})
                assert call('usb_prevent_allow')==1
                cbw(1,0x28,size=512,lba=0xfffffffe,count=1);call('usb_read10')
                menu_reenter();ready(0);ready(1)
                cbw(1,0x28,size=512,lba=224,count=1);assert call('usb_read10')==1
                assert r.read(BUFFER,12)==b'HOST USB OK!'
            # Real BOT reset caller resets per-LUN errors/selection but keeps
            # host ownership and dirty writes: it is not a menu exit/eject.
            host_write(224,data_sector)
            assert u32(STATE+564)==1 and u32(STATE+568)==1
            call(0x2083ee4)
            assert u32(STATE+560)==0 and u32(STATE+572)==0
            assert u32(STATE+564)==1 and u32(STATE+568)==1
            assert r.read(STATE+588,6)==bytes(6)
            ready()
            call('usb_detach');ready()
            # Transfer errors produce sense/failed CSW and clear the read buffer.
            read=SD_NEW+0x208ec20-SD_START
            cbw(1,0x28,size=512,lba=224,count=1)
            assert call('usb_read10',handlers={read:lambda _:0xffffffff})==1
            assert sense()==b'\x03\x11\0' and r.read(BUFFER,512)==bytes(512)
            call(0x20858d0);assert r.read(0x2308db8)==b'\1'
            # Invalid CBWs never select a new medium or perform storage writes.
            snapshot=bytes(disk)
            cbw(2,0x28,size=512,lba=0,count=1)
            assert r.read(0x2308c32)==b'\3'
            cbw(1,0x28,length=17,size=512,lba=0,count=1)
            assert r.read(0x2308c32)==b'\3' and bytes(disk)==snapshot
            # A 16-byte unsupported CDB must not overwrite the native sense area.
            r.write(SENSE,b'\x05\x24\0')
            cbw(1,0x88,length=16)
            assert r.read(CBW+14)==b'\x10' and r.read(0x2308c32)!=b'\3'
            assert sense()==b'\x05\x24\0'
            r.write(CBW,b'BAD!');r.write(0x2308c38,b'\0');call('usb_decode_cbw')
            assert r.read(0x2308c32)==b'\3' and bytes(disk)==snapshot
            # Removal is reported as absent medium; reinsertion stays latched.
            r.write(0x300f46,b'\x04')
            cbw(1,0,length=6);call('usb_test_ready')
            assert sense()==b'\x02\x3a\0'
            r.write(0x300f46,b'\0')
            cbw(1,0,length=6);call('usb_test_ready')
            assert sense()==b'\x02\x3a\0'
            assert bytes(disk)==snapshot and bytes(r.a_disk)==a_before
            # Independent fixture state represents a new boot for the layout
            # change case; this does not claim live remount after removal.
            r.write(STATE,bytes(664));r.write(G1_NEW,bytes(0x400));r.write(G2_NEW,bytes(0x40))
            assert call('mount_b')==0
            ready()
            changed=bytearray(disk[63*512:64*512]);changed[13]=2
            host_write(63,changed)
            assert call('usb_end_b')==0xffffffff
            assert u32(STATE+552)==1
            menu_reenter()
            assert u32(STATE+552)==1,'new USB session cleared the layout safety latch'
            r.write(DATA,b'B:\\TEST.TXT\0rb\0');assert call('fs_0',DATA,DATA+12)==0
            assert bytes(r.a_disk)==a_before
            assert r.command(f'z0,{fifo_setup:x},2')=='OK'
            report={'scope':__doc__,'kernel_sha256':m['output_sha256'],
                    'qemu_sha256':hashlib.sha256(a.qemu.read_bytes()).hexdigest(),
                    'fixtures':'SD init/CSD, A NAND sectors, RTOS semaphores and USB FIFO hardware setup; injected USB setup/payload memory',
                    'cases':records}
            (out/'usb-qemu-validation.json').write_text(json.dumps(report,indent=2)+'\n')
            print(f'PASS {len(records)} USB component operations; {out}/usb-qemu-validation.json')
        finally:
            if r:r.sock.close()
            if q.poll()is None:q.terminate()
            q.wait(timeout=10)


if __name__=='__main__':main()
