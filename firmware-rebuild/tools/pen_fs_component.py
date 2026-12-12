"""Generated read-only PEN FAT12 medium, explicit physical-block boundary.

This is a SOFTWARE COMPONENT exercise. BLOCK_READ/WRITE are not selected C;
their return/RET is an explicit medium fixture. It is NOT NAND/MMIO validation.
No selected C result/return/active frame or cross-implementation output is set.
"""
import collections,struct,hashlib
from pathlib import Path
from types import SimpleNamespace
from fs_stream_oracle_common import (BASE,GLOBALS,GLOBALS_SIZE,SC,CC,FC,SB,FB,CWD,READY,THRESHOLDS,FAT_ERROR,sector_record,cluster_record,BLOCK_READ,BLOCK_WRITE,CacheGuestAdapter)
from test_messagebox_natural import NaturalRemote
from test_system_c import RET
W=lambda *v:struct.pack('<'+'I'*len(v),*(x&0xffffffff for x in v))
CLUSTER_BUFFERS=[0x2680000+16384*i for i in range(4)]
LARGE_HEAP_START=0x2400100;LARGE_HEAP_END=0x25f0000
SPC=16;CLUSTER_BYTES=SPC*512;DATA=42

def short(name,attr,cluster,size):
    assert len(name)==11
    record=bytearray(32);record[:11]=name;record[11]=attr
    struct.pack_into('<HHHI',record,22,0x4a21,0x5822,cluster,size);return bytes(record)
def fat12(mapping):
    result=bytearray(512);result[:3]=bytes.fromhex('f0ffff')
    for c,v in mapping.items():
        p=c*3//2
        if c&1:result[p]=(result[p]&15)|((v&15)<<4);result[p+1]=(v>>4)&255
        else:result[p]=v&255;result[p+1]=(result[p+1]&240)|((v>>8)&15)
    return bytes(result)
def disk_image(model,*,file_present=True):
    count=(len(model)+CLUSTER_BYTES-1)//CLUSTER_BYTES
    mapping={2:0xfff,3:0xfff}
    if file_present:mapping.update({4+i:(5+i if i<count-1 else 0xfff)for i in range(count)})
    disk={i:bytes(512)for i in range(20,DATA+(count+2)*SPC)}
    disk[20]=fat12(mapping);disk[30]=disk[20]
    disk[40]=short(b'\xcf\xb5\xcd\xb3       ',16,2,0)+bytes(480)
    directory=short(b'.          ',16,2,0)+short(b'..         ',16,0,0)+short(b'\xca\xfd\xbe\xdd       ',16,3,0)
    disk[DATA]=directory+bytes(512-len(directory))
    directory=short(b'.          ',16,3,0)+short(b'..         ',16,2,0)
    if file_present:directory+=short(b'PEN     LIB',32,4,len(model))
    disk[DATA+SPC]=directory+bytes(512-len(directory))
    if file_present:
        for i in range((len(model)+511)//512):disk[DATA+2*SPC+i]=(model[i*512:(i+1)*512]+bytes(512))[:512]
    return disk
def disk_digest(disk):
    h=hashlib.sha256()
    for sector,data in sorted(disk.items()):h.update(W(sector));h.update(data)
    return h.hexdigest()

class ComponentRemote(NaturalRemote):
    """Actual C observation plus the two explicitly scoped medium interfaces."""
    def __init__(self,r):
        super().__init__(r);self.medium=None
    def command(self,command):
        result=self.remote.command(command)
        if command!='c':return result
        while True:
            registers=self.remote.regs();pc=registers[16]
            if pc in self.negative:
                if self.failure:
                    import json
                    report={'classification':'SELECTED_OLD_ENTRY_GUARD_STOP_BEFORE_BODY','registers':registers,'PC':hex(pc),'SP':hex(registers[18]),'ICU_0260_through_0292':self.remote.read(0x40260,0x33).hex(),'original_vector_words_0x2000000_0x200':self.remote.read(0x2000000,0x200).hex(),'PC_or_return_or_frame_written':False}
                    if 0x2000000<=registers[18]<0x27fff00:report['stack256']=self.remote.read(registers[18],256).hex()
                    if 0x2000020<=pc<0x27fff80:report['PC_window128']=self.remote.read(pc-32,128).hex()
                    self.failure.write_text(json.dumps(report,indent=2)+'\n')
                raise AssertionError(('old selected body reached',hex(pc),registers))
            if pc in(BLOCK_READ,BLOCK_WRITE):
                assert self.medium is not None,'unmounted explicit medium boundary'
                value=CacheGuestAdapter.block(self.medium,registers)
                # This is deliberately disclosed as the non-C hardware boundary.
                registers[4]=value;registers[16]=RET;self.remote.setregs(registers)
                result=self.remote.command('c');continue
            if pc not in self.positive:return result
            self.real_entries.append({'function':self.positive[pc],'PC':pc,'SP':registers[18],'args':registers[6:10]})
            assert self.remote.command(f'z0,{pc:x},2')=='OK';assert self.remote.command('s').startswith(('T05','S05'));assert self.remote.command(f'Z0,{pc:x},2')=='OK'
            result=self.remote.command('c')

def mount(g,n,disk):
    r=g.remote;r.write(BASE,bytes(0xc000));r.write(LARGE_HEAP_START,bytes([0x6a])*(LARGE_HEAP_END-LARGE_HEAP_START))
    for buffer in CLUSTER_BUFFERS:r.write(buffer,bytes(CLUSTER_BYTES))
    state=bytearray(GLOBALS_SIZE)
    def put(address,data):state[address-GLOBALS:address-GLOBALS+len(data)]=data
    put(SC,b''.join(sector_record(0,0,p)for p in SB));put(CC,b''.join(cluster_record(0,0,p)for p in CLUSTER_BUFFERS));put(FC,b''.join(sector_record(0,0,p)for p in FB))
    for address,value in[(0x2308a76,SPC),(0x2308a78,10),(0x2308a7c,CLUSTER_BYTES),(0x2308a98,128),(0x2308a9a,2),(0x2308aac,0xff8),(0x2308aa8,128)]:put(address,struct.pack('<H',value))
    for address,value in[(0x2308a84,20),(0x2308a88,30),(0x2308a8c,40),(0x2308a90,DATA),(FAT_ERROR,0x12345678)]:put(address,W(value))
    put(0x2308a74,b'\x02');put(0x2308a9c,b'\x01');r.write(GLOBALS,state);r.write(0x2308840,W(0));r.write(0x2391878,W(*CWD))
    for address in CWD:r.write(address,b'\\\0'+bytes(520))
    r.write(0x2319a00,bytes(0xb00));r.write(0x2319df8,W(BASE+0xf100));r.write(0x2268278,W(0x76543210))
    for address in(0x2319ed0,0x2319ef4):r.write(address,W(address,address)+bytes([1,1,0xa5,0x5a]))
    r.write(READY,W(1));r.write(THRESHOLDS,struct.pack('<3H',0xfff8,0xff8,0xfff8))
    r.medium=SimpleNamespace(remote=r.remote,model={'disk':dict(disk),'status':{},'partial':{},'counters':collections.Counter()},events=[])
    for address in(BLOCK_READ,BLOCK_WRITE):r.add(address)
    value,events=g.run(n['native_heap_init'],[LARGE_HEAP_START,LARGE_HEAP_END]);assert value==0 and not events
