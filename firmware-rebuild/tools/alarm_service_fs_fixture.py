"""Generated FAT12 alarm medium; only block read/write returns are a fixture."""
import collections,hashlib,struct
from fs_stream_oracle_common import (BASE,GLOBALS,GLOBALS_SIZE,SC,CC,FC,SB,CB,FB,CWD,READY,THRESHOLDS,FAT_ERROR,sector_record,cluster_record,BLOCK_READ,BLOCK_WRITE,CacheGuestAdapter,HEAP,HEAP_SIZE,HEAP_GLOBALS)

def w(v):return struct.pack('<I',v&0xffffffff)
def words(*v):return b''.join(w(a)for a in v)
def short(name,attr,start,size):
 b=bytearray(32);b[:11]=name;b[11]=attr;struct.pack_into('<HHHI',b,22,0x4a21,0x5822,start,size);return bytes(b)
def fat12(mapping):
 raw=bytearray(512);raw[:3]=bytes.fromhex('f0ffff')
 for c,v in mapping.items():
  at=c*3//2
  if c&1:raw[at]=(raw[at]&15)|((v&15)<<4);raw[at+1]=(v>>4)&255
  else:raw[at]=v&255;raw[at+1]=(raw[at+1]&240)|((v>>8)&15)
 return bytes(raw)
def time(h=0,m=0,s=0,attr=0x80,msec=0,days=44984):return struct.pack('<BBBBHH',h,m,s,attr,msec,days)
def record(y=2006,month=5,day=1,t=None,label=b'',path=bytes.fromhex('c9d0ceb4c9e8d6c3')):
 t=time(attr=0,days=38471)if t is None else t
 return struct.pack('<HBBBB',y,month,day,0,0)+t+(label+b'\0').ljust(13,b'\0')+(path+b'\0').ljust(200,b'\0')+b'\0'
def payload(daily=None,records=None):
 data=bytearray(1524);data[200:1340]=b''.join(records or[record()for _ in range(5)]);data[1500:1524]=b''.join(daily or[time()for _ in range(3)]);return bytes(data)
def disk_image(data=None,*,length=None,file=True,config=True,system=True):
 data=payload()if data is None else data;length=len(data)if length is None else length;clusters=(length+511)//512
 mapping={2:0xfff,3:0xfff}
 if file and clusters:
  mapping.update({4+i:4+i+1 if i<clusters-1 else 0xfff for i in range(clusters)})
 disk={i:bytes(512)for i in range(20,75)};disk[20]=fat12(mapping)
 if system:
  disk[40]=short(b'\xcf\xb5\xcd\xb3       ',16,2,0)+bytes(480)
  d=short(b'.          ',16,2,0)+short(b'..         ',16,0,0)
  if config:d+=short(b'\xc5\xe4\xd6\xc3       ',16,3,0)
  disk[42]=d+bytes(512-len(d))
 if config:
  d=short(b'.          ',16,3,0)+short(b'..         ',16,2,0)
  if file:d+=short(b'ALARM   DAT',32,4 if clusters else 0,length)
  disk[43]=d+bytes(512-len(d))
 for i in range(clusters):disk[44+i]=(data[i*512:i*512+512]+bytes(512))[:512]
 return disk

def mount(g,lookup,disk,*,heap_bytes=HEAP_SIZE,status=None,partial=None):
 r=g.remote;r.write(BASE,bytes(0xc000));r.write(HEAP,b'\x6a'*HEAP_SIZE);state=bytearray(GLOBALS_SIZE)
 def put(a,b):state[a-GLOBALS:a-GLOBALS+len(b)]=b
 put(SC,b''.join(sector_record(0,0,p)for p in SB));put(CC,b''.join(cluster_record(0,0,p)for p in CB));put(FC,b''.join(sector_record(0,0,p)for p in FB))
 for a,v in [(0x2308a76,1),(0x2308a78,10),(0x2308a7c,512),(0x2308a98,32),(0x2308a9a,2),(0x2308aac,0xff8),(0x2308aa8,7)]:put(a,struct.pack('<H',v))
 for a,v in [(0x2308a84,20),(0x2308a88,30),(0x2308a8c,40),(0x2308a90,42),(FAT_ERROR,0x12345678)]:put(a,w(v))
 put(0x2308a74,b'\x02');put(0x2308a9c,b'\x01');r.write(GLOBALS,state);r.write(0x2308840,w(0));r.write(0x2391878,words(*CWD))
 for a in CWD:r.write(a,b'\\\0'+bytes(520))
 r.write(0x2319a00,bytes(0xb00));r.write(0x2319df8,w(BASE+0xf100));r.write(0x2268278,w(0x76543210))
 for a in [0x2319ec4+12,0x2319ec4+48]:r.write(a,w(a)+w(a)+bytes([1,1,0xa5,0x5a]))
 r.write(READY,w(1));r.write(THRESHOLDS,struct.pack('<3H',0xfff8,0xff8,0xfff8))
 g.model={'disk':dict(disk),'status':dict(status or{}),'partial':dict(partial or{}),'counters':collections.Counter()};g.events=[]
 assert not{BLOCK_READ,BLOCK_WRITE}&g.negative
 def block(receiver,regs):
  before=len(receiver.events);value=CacheGuestAdapter.block(receiver,regs);receiver.last_block_events.extend(dict(event,actual_buffer_hex=receiver.remote.read(regs[9],regs[8]*512).hex())for event in receiver.events[before:]);return value
 for a in [BLOCK_READ,BLOCK_WRITE]:
  if a not in g.remote.active:assert r.command(f'Z0,{a:x},2')=='OK'
 g.boundary_handlers={BLOCK_READ:block,BLOCK_WRITE:block}
 assert g.run(lookup['native_heap_init'],[HEAP+0x100,HEAP+heap_bytes-0x100])[0]==0

def snapshot(g):
 return {'FS_globals':g.remote.read(GLOBALS,GLOBALS_SIZE).hex(),'arena':g.remote.read(BASE,0xc000).hex(),'heap':g.remote.read(HEAP,HEAP_SIZE).hex(),'heap_globals':g.remote.read(HEAP_GLOBALS,20).hex(),
 'runtime_errno':g.remote.read(0x2268278,4).hex(),'semaphores':g.remote.read(0x2319ed0,12).hex()+g.remote.read(0x2319ef4,12).hex(),'current_alarm8':g.remote.read(0x3fc0,8).hex(),
 'block_events':g.last_block_events,'disk':{str(k):hashlib.sha256(v).hexdigest()for k,v in sorted(g.model['disk'].items())}}
