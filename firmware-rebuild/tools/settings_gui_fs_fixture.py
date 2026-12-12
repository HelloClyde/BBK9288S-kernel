"""Generated FAT12 medium; C filesystem/cache/heap/ROS execute unchanged."""
import collections,hashlib,struct
from types import SimpleNamespace
from fs_stream_oracle_common import (BASE,GLOBALS,GLOBALS_SIZE,SC,CC,FC,SB,CB,FB,CWD,READY,THRESHOLDS,FAT_ERROR,sector_record,cluster_record,BLOCK_READ,BLOCK_WRITE,CacheGuestAdapter)
def w(v):return struct.pack('<I',v&0xffffffff)
def short(name,attr,start,size):
 b=bytearray(32);b[:11]=name;b[11]=attr;struct.pack_into('<HHHI',b,22,0x4a21,0x5822,start,size);return bytes(b)
def mount(g,record):
 r=g.remote;r.write(BASE,bytes(0xc000));state=bytearray(GLOBALS_SIZE)
 def put(a,b):state[a-GLOBALS:a-GLOBALS+len(b)]=b
 put(SC,b''.join(sector_record(0,0,p)for p in SB));put(CC,b''.join(cluster_record(0,0,p)for p in CB));put(FC,b''.join(sector_record(0,0,p)for p in FB))
 for a,v in [(0x2308a76,1),(0x2308a78,10),(0x2308a7c,512),(0x2308a98,32),(0x2308a9a,2),(0x2308aac,0xff8),(0x2308aa8,5)]:put(a,struct.pack('<H',v))
 for a,v in [(0x2308a84,20),(0x2308a88,30),(0x2308a8c,40),(0x2308a90,42),(FAT_ERROR,0x12345678)]:put(a,w(v))
 put(0x2308a74,b'\x02');put(0x2308a9c,b'\x01');r.write(GLOBALS,state);r.write(0x2308840,w(0));r.write(0x2391878,b''.join(w(a)for a in CWD))
 for a in CWD:r.write(a,b'\\\0'+bytes(520))
 r.write(0x2319a00,bytes(0xb00));r.write(0x2319df8,w(BASE+0xf100));r.write(0x2268278,w(0x76543210))
 for a in [0x2319ec4+12,0x2319ec4+48]:r.write(a,w(a)+w(a)+bytes([1,1,0xa5,0x5a]))
 r.write(READY,w(1));r.write(THRESHOLDS,struct.pack('<3H',0xfff8,0xff8,0xfff8))
 fat=bytearray(512);fat[:3]=bytes.fromhex('f0ffff')
 for c in [2,4]:
  p=c*3//2;fat[p]=255;fat[p+1]=(fat[p+1]&240)|15
 disk={20:bytes(fat),**{i:bytes(512)for i in range(21,42)}}
 disk[40]=short(b'\xcf\xb5\xcd\xb3       ',16,2,0)+bytes(480)
 directory=short(b'.          ',16,2,0)+short(b'..         ',16,0,0)+short(b'\xcf\xb5\xcd\xb3\xc9\xe8\xd6\xc3INI',32,4,28)
 disk[42]=directory+bytes(512-len(directory));disk[44]=record+bytes(512-len(record))
 g.fs_model=SimpleNamespace(remote=r,model={'disk':disk,'status':{},'partial':{},'counters':collections.Counter()},events=[])
 def block(remote,v):
  g.fs_model.events=[];value=CacheGuestAdapter.block(g.fs_model,v);return value,{'block':g.fs_model.events[-1]}
 return {BLOCK_READ:block,BLOCK_WRITE:block}
def snapshot(g):
 directory=g.fs_model.model['disk'][42];cluster=struct.unpack_from('<H',directory,64+26)[0];length=struct.unpack_from('<I',directory,64+28)[0]
 file_sector=42+cluster-2
 return {'globals':g.remote.read(GLOBALS,GLOBALS_SIZE).hex(),'arena':g.remote.read(BASE,0xc000).hex(),
  'cwd':g.remote.read(0x2391878,16).hex(),'disk':{str(k):hashlib.sha256(v).hexdigest()for k,v in sorted(g.fs_model.model['disk'].items())},
  'record_cluster':cluster,'record_size':length,'record_on_disk':g.fs_model.model['disk'][file_sector][:length].hex(),'counters':dict(g.fs_model.model['counters'])}
