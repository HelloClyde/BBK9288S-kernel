"""Execute the relocated FAT code with a sector-boundary SD fixture.

The real TSW600 SPI transport is replaced only in this isolated QEMU test.
This validates FAT/ABI/volume isolation, not electrical SD operation.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import time

from verify_backlight_qemu import Remote, STACK
from build_sd_candidate import FS_START,FS_NEW,SD_START,SD_NEW,EXT,STATE,G1_NEW,G2_NEW,BASE,BUILD_DIR,CANDIDATE_NAME,RESERVE
import config
from model_fixture import inject_loader

from patch_firmware import load,words

HERE=Path(__file__).resolve().parents[1]
RET=0x027ff020
STOP=0x027ff040
DATA=0x027e0000


def fat16_fixture():
    start,total,fatsz=63,16384,64
    disk=bytearray((start+total)*512)
    disk[446:462]=struct.pack('<B3sB3sII',0,b'\0'*3,6,b'\0'*3,start,total)
    disk[510:512]=b'\x55\xaa'
    v=bytearray(512);v[:11]=b'\xeb\x3c\x90TSW600  '
    struct.pack_into('<HBHBHHBHHHII',v,11,512,1,1,2,512,total,0xf8,fatsz,32,64,start,0)
    v[36:62]=struct.pack('<BBBI11s8s',0x80,0,0x29,0x12345678,b'CARD       ',b'FAT16   ')
    v[510:512]=b'\x55\xaa';disk[start*512:(start+1)*512]=v
    for index in range(2):
        off=(start+1+index*fatsz)*512
        struct.pack_into('<3H',disk,off,0xfff8,0xffff,0xffff)
    root=(start+1+2*fatsz)*512
    disk[root:root+11]=b'TEST    TXT';disk[root+11]=0x20
    struct.pack_into('<H',disk,root+26,2);struct.pack_into('<I',disk,root+28,12)
    data=(start+1+2*fatsz+32)*512
    disk[data:data+12]=b'hello B SD!\n'
    return disk


class TestRemote(Remote):
    def read(self,addr,size=1):
        return b''.join(super(TestRemote,self).read(addr+off,min(512,size-off))for off in range(0,size,512))

    def write(self,addr,data):
        for offset in range(0,len(data),512):super().write(addr+offset,data[offset:offset+512])

    def regs(self):return list(struct.unpack('<21I',bytes.fromhex(self.command('g'))))
    def setregs(self,values):assert self.command('G'+struct.pack('<21I',*values).hex())=='OK'

    def invoke4(self,entry,args=(),stop=STOP,disk=None,handlers=None,psr=0):
        values=[0]*21;values[6:6+min(len(args),4)]=args[:4]
        values[16]=entry;values[17]=psr;values[18]=STACK
        self.write(STACK,struct.pack('<I',stop)+struct.pack('<'+'I'*len(args[4:]),*args[4:]));self.setregs(values)
        assert self.command(f'Z0,{stop:x},2')=='OK'
        io=[]
        while True:
            answer=self.command('c')
            assert answer.startswith(('T05','S05')),answer
            values=self.regs();pc=values[16]
            if pc==stop:break
            if handlers and pc in handlers:
                handled=handlers[pc](values)
                values[4]=handled&0xffffffff
                values[16]=RET;self.setregs(values);continue
            if disk is None:raise AssertionError(f'unexpected PC {pc:#x}')
            read=SD_NEW+0x208ec20-SD_START;write=SD_NEW+0x208ed1e-SD_START
            if pc in (0x2081e62,0x2081ec0):
                medium=self.a_disk;lba,count,buffer=values[7:10]
                offset=(lba-32+63)*512;size=count*512;reading=pc==0x2081e62;label='A'
            elif pc in (read,write):
                medium=disk;lba,buffer=values[6:8];offset=lba*512;size=512;reading=pc==read;label='B'
            else:raise AssertionError(f'unexpected PC {pc:#x}')
            assert offset>=0 and offset+size<=len(medium),(hex(pc),lba)
            if reading:self.write(buffer,medium[offset:offset+size])
            else:medium[offset:offset+size]=self.read(buffer,size)
            io.append((label+(' read' if reading else ' write'),lba))
            values[4]=0;values[16]=RET;self.setregs(values)
        assert self.command(f'z0,{stop:x},2')=='OK'
        return values[4],io


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--qemu',type=Path,default=config.QEMU)
    p.add_argument('--kernel',type=Path,default=BUILD_DIR/(CANDIDATE_NAME+'.bin'))
    a=p.parse_args();m=json.loads(a.kernel.with_suffix('.json').read_text());syms={k:int(v,16)for k,v in m['symbols'].items()}
    out=a.kernel.parent;disk=fat16_fixture();records=[]
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    with (out/'sd-qemu.log').open('w') as log:
        env=dict(os.environ);env['PATH']=str(a.qemu.parent)+os.pathsep+env.get('PATH','')
        q=subprocess.Popen([str(a.qemu),'-M','bbk9288s','-kernel',str(a.kernel),'-S',
                            '-display','none','-serial','none','-monitor','none',
                            '-gdb',f'tcp:127.0.0.1:{port}'],stderr=log,stdout=subprocess.DEVNULL,env=env,
                           creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        r=None
        try:
            until=time.monotonic()+10
            while True:
                try:r=TestRemote(port);break
                except ConnectionRefusedError:
                    if q.poll() is not None or time.monotonic()>until:raise
                    time.sleep(.05)
            # Run actual bootstrap; the tail is cleared before native reset.
            inject_loader(r)
            reset=0x0200468a
            r.invoke4(int(m['bootstrap'],16),stop=reset)
            assert struct.unpack('<I',r.read(BASE,4))[0]==reset
            assert r.read(reset,8)==bytes.fromhex(m['reset_prologue'])
            assert r.read(EXT,16)==(out/'bridge.bin').read_bytes()[:16]
            original_end=BASE+config.SOURCE.stat().st_size-64
            assert r.read(original_end,128)==bytes(128)
            records.append({'bootstrap':'copied extension, restored vector, cleared BSS staging'})
            r.write(RET,bytes.fromhex('4006'))
            # Native data initialization and real allocator, only RTOS semaphores
            # are stubbed because no scheduler is started in this component test.
            for address in (0x209331c,0x2093274):r.write(address,bytes.fromhex('046c4006'))
            r.invoke4(0x2004772)
            r.invoke4(0x209727a,(EXT+RESERVE-1,0x26fffff))
            # Exercise the actual relocated donor's no-card branches before
            # replacing transport with the fixture; do not claim a card model.
            r.write(0x300f46,b'\x04');r.write(DATA,bytes([0x5a])*512)
            for original,args in ((0x208e3a4,()),(0x208ec20,(0,DATA)),(0x208ed1e,(0,DATA))):
                value,_=r.invoke4(SD_NEW+original-SD_START,args)
                assert value==0xffffffff,(hex(original),hex(value))
            assert r.read(DATA,512)==bytes([0x5a])*512
            for name in ('pio_read','pio_write'):
                value,_=r.invoke4(syms[name],(DATA,))
                assert value==0xffffffff
                assert struct.unpack('<I',r.read(STATE+28,4))[0]==1
            records.append({'donor_no_card':'init/read/write reject; PIO no-card exit; buffer intact'})
            # The two native entry points below are the sole fixture boundary.
            init=SD_NEW+0x208e3a4-SD_START
            r.write(init,bytes.fromhex('046c4006'))
            r.write(SD_NEW+0x208eafc-SD_START,load(4,len(disk)//512)+words(0xc018,0x3c64,0x6c04,0x0640))
            r.write(0x20803f6,bytes.fromhex('046c4006'))
            r.a_disk=fat16_fixture()
            r.a_disk[224*512:224*512+12]=b'hello A NAND'
            a_disk_before=bytes(r.a_disk)
            for address in (SD_NEW+0x208ec20-SD_START,SD_NEW+0x208ed1e-SD_START,0x2081e62,0x2081ec0):
                assert r.command(f'Z0,{address:x},2')=='OK'
            r.write(0x300f46,b'\0')
            def call(name,*args):
                val,io=r.invoke4(syms[name],args,disk=disk)
                records.append({'function':name,'args':[hex(v)for v in args],'return':hex(val),'io':io})
                (out/'sd-qemu-progress.json').write_text(json.dumps(records,indent=2)+'\n')
                return val
            value=call('fs_22',0,0,0,0)
            assert value==0,{'mount':hex(value),'state':r.read(STATE,32).hex(),'b_globals':r.read(G1_NEW,0x400).hex()}
            assert r.read(STATE,4)==bytes(4),'A init probed optional SD'
            assert r.read(STATE+548,4)==bytes(4),'A init configured optional SD'
            assert call('mount_b')==0
            assert struct.unpack('<7I',r.read(STATE,28))[:5]==(1,0,0,63,16384)
            assert call('fs_18',0,DATA+0x800)==0
            assert call('fs_18',1,DATA+0x900)==0
            a_globals=r.read(0x2308840,0x400)
            # Verify B native structs and wrappers using ordinary SDK calls.
            r.write(DATA,b'B:\\TEST.TXT\0rb\0')
            handle=call('fs_0',DATA,DATA+12)
            assert handle,{'open_errno':r.read(G1_NEW+0x264,4).hex()}
            assert r.read(handle+60,2)==b'\x01\0'
            assert call('fs_2',DATA+0x100,1,12,handle)==12
            assert r.read(DATA+0x100,12)==b'hello B SD!\n'
            assert call('fs_5',handle)==12
            assert call('fs_1',handle)==0
            # Find blocks use the original 9288S ABI (drive at +16, name +18).
            finds=[]
            for pattern in (b'B:\\*.*\0',b'B:\\*\0',b'B:\\TEST.TXT\0',b'B:\\\0'):
                r.write(DATA,pattern)
                value=call('fs_15',DATA,0,DATA+0x400)
                finds.append([pattern.decode(),hex(value),r.read(G1_NEW+0x260,8).hex()])
                if value!=0xffffffff:break
            assert value==0,finds
            assert r.read(DATA+0x400+16,2)==b'\x01\0'
            assert call('fs_17',DATA+0x400)==0
            r.write(DATA,b'B:\\NEW.TXT\0wb\0')
            handle=call('fs_0',DATA,DATA+11)
            assert handle
            message=b'written through original FAT16 ABI\n'
            r.write(DATA+0x100,message)
            assert call('fs_3',DATA+0x100,1,len(message),handle)==len(message)
            assert call('fs_1',handle)==0
            r.write(DATA,b'B:\\NEW.TXT\0rb\0')
            handle=call('fs_0',DATA,DATA+11);assert handle
            assert call('fs_2',DATA+0x200,1,len(message),handle)==len(message)
            assert r.read(DATA+0x200,len(message))==message
            assert call('fs_1',handle)==0
            assert call('fs_9',DATA)==0
            assert call('fs_29')!=0xffffffff
            # Directory, relative path, multi-sector allocation and seek.
            r.write(DATA,b'B:\\SUB\0')
            assert call('fs_12',DATA)==0
            assert call('fs_11',DATA)==0
            assert call('fs_19',DATA+0x500,128)==DATA+0x500
            assert r.read(DATA+0x500,5)==b'\\SUB\0',r.read(DATA+0x500,32)
            r.write(DATA,b'LARGE.BIN\0wb\0')
            handle=call('fs_0',DATA,DATA+10);assert handle
            large=bytes((i*31+7)&255 for i in range(1800))
            r.write(DATA+0x1000,large)
            assert call('fs_3',DATA+0x1000,1,len(large),handle)==len(large)
            assert call('fs_1',handle)==0
            r.write(DATA,b'LARGE.BIN\0B:\\SUB\\RENAMED.BIN\0')
            assert call('fs_10',DATA,DATA+10)==0
            r.write(DATA,b'RENAMED.BIN\0rb\0')
            handle=call('fs_0',DATA,DATA+12);assert handle
            assert call('fs_4',handle,509,0)==509
            assert call('fs_2',DATA+0x2000,1,1100,handle)==1100
            assert r.read(DATA+0x2000,1100)==large[509:1609]
            assert call('fs_1',handle)==0
            # Cross-volume rename must fail without touching either medium.
            r.write(DATA,b'B:\\SUB\\RENAMED.BIN\0A:\\BAD.BIN\0')
            assert call('fs_10',DATA,DATA+19)==0xffffffff
            assert call('fs_29')!=0xffffffff
            assert r.read(0x2308840,0x400)==a_globals,'B calls changed A volume globals'
            assert bytes(r.a_disk)==a_disk_before,'B writes changed A disk'
            # Clear all B state and native caches, then remount the same disk.
            r.write(G1_NEW,bytes(0x400));r.write(G2_NEW,bytes(0x40));r.write(STATE,bytes(556))
            assert call('mount_b')==0
            r.write(DATA,b'B:\\SUB\\RENAMED.BIN\0rb\0')
            handle=call('fs_0',DATA,DATA+19);assert handle
            assert call('fs_2',DATA+0x2000,1,len(large),handle)==len(large)
            assert r.read(DATA+0x2000,len(large))==large
            assert call('fs_1',handle)==0
            # Test the GUI ABI/volume selection without rendering the native UI.
            for address in (0x205e672,0x205b958):assert r.command(f'Z0,{address:x},2')=='OK'
            for selected in (1,0,0xffffffff):
                seen=[];r.write(DATA+0x600,b'A:\\\0')
                info=DATA+0x700
                r.write(info,struct.pack('<8I',0,1,0,255,DATA+0x600,0,0,0))
                def popup(reg):
                    menu=struct.unpack('<10I',r.read(reg[6],40))
                    assert menu[0]==2 and menu[2:5]==(20,60,1)
                    assert r.read(menu[1],3)==b'A: '
                    assert r.read(menu[1]+20,5)==b'B: SD'
                    seen.append('menu');return selected
                def dialog(reg):
                    fields=struct.unpack('<8I',r.read(reg[7],32))
                    assert r.read(fields[4],4)==(b'B:\\\0' if selected==1 else b'A:\\\0')
                    assert struct.unpack('<I',r.read(STATE+8,4))[0]==selected
                    r.write(reg[7],struct.pack('<I',3))
                    seen.append('dialog');return 1
                value,_=r.invoke4(syms['gui_file_dialog'],(0,info),handlers={0x205e672:popup,0x205b958:dialog})
                assert value==(2 if selected==0xffffffff else 1)
                assert seen==(['menu'] if selected==0xffffffff else ['menu','dialog'])
                assert struct.unpack('<I',r.read(STATE+8,4))[0]==0
                if selected!=0xffffffff:assert r.read(info,4)==struct.pack('<I',3)
                records.append({'gui_selection':hex(selected),'calls':seen})
            for address in (0x205e672,0x205b958):assert r.command(f'z0,{address:x},2')=='OK'
            # Observed removal latches the volume off, including after reinsertion.
            r.write(DATA,b'B:\\TEST.TXT\0rb\0')
            handle=call('fs_0',DATA,DATA+12);assert handle
            r.write(0x300f46,b'\x04')
            assert call('fs_2',DATA+0x100,1,12,handle)==0
            assert struct.unpack('<I',r.read(STATE+552,4))[0]==1
            r.write(0x300f46,b'\0');before=bytes(disk)
            assert call('fs_0',DATA,DATA+12)==0
            assert call('b_raw_write',1,32,1,DATA)==0xffffffff
            call('fs_1',handle)
            assert bytes(disk)==before,'removed-card cache was written after reinsertion'
            # An unavailable B volume falls back to A without a drive menu.
            assert r.command('Z0,205b958,2')=='OK'
            r.write(DATA+0x600,b'B:\\\0')
            r.write(info,struct.pack('<8I',0,1,0,255,DATA+0x600,0,0,0))
            def fallback(reg):
                p=struct.unpack_from('<I',r.read(reg[7]+16,4))[0]
                assert r.read(p,4)==b'A:\\\0'
                return 1
            value,_=r.invoke4(syms['gui_file_dialog'],(0,info),handlers={0x205b958:fallback})
            assert value==1
            assert r.command('z0,205b958,2')=='OK'
            records.append({'gui_unavailable_b':'A fallback, no volume menu'})
            assert r.read(0x2308840,0x400)==a_globals
            assert bytes(r.a_disk)==a_disk_before
            # Test partition variants and reject incompatible/corrupt media.
            superfloppy=bytearray(fat16_fixture()[63*512:])
            bad_signature=fat16_fixture();bad_signature[510:512]=bytes(2)
            fat32=fat16_fixture();struct.pack_into('<H',fat32,63*512+17,0)
            unsupported=fat16_fixture();unsupported[450]=0x0b
            for label,medium,expected in (('superfloppy',superfloppy,0),
                                         ('bad MBR signature',bad_signature,0xffffffff),
                                         ('FAT32 BPB',fat32,0xffffffff),
                                         ('FAT32 partition type',unsupported,0xffffffff)):
                r.write(G1_NEW,bytes(0x400));r.write(G2_NEW,bytes(0x40));r.write(STATE,bytes(556))
                value,io=r.invoke4(syms['b_raw_init'],disk=medium)
                assert value==expected,(label,hex(value))
                if label=='superfloppy':assert struct.unpack('<2I',r.read(STATE+12,8))==(0,16384)
                records.append({'partition_case':label,'return':hex(value),'io':io})
            report={'scope':'native FAT16 with sector-boundary SD fixture, no physical SD acceptance',
                    'fixtures':{'A':'separate synthetic FAT16 sectors; original NAND init stubbed',
                                'B':'donor init/CSD fixture; read/write intercepted at sector entry',
                                'RTOS':'semaphore wait/signal stubbed; no scheduler test',
                                'GUI':'popup/dialog entries mocked; argument/result routing only'},
                    'qemu':str(a.qemu.resolve()),'qemu_sha256':hashlib.sha256(a.qemu.read_bytes()).hexdigest(),
                    'cases':records,'kernel_sha256':m['output_sha256']}
            (out/'sd-qemu-validation.json').write_text(json.dumps(report,indent=2)+'\n')
            (out/'sd-fixture-after.img').write_bytes(disk)
            print(f'PASS {len(records)} operations; {out}/sd-qemu-validation.json')
        finally:
            if r:r.sock.close()
            if q.poll() is None:q.terminate()
            q.wait(timeout=10)


if __name__=='__main__':main()
