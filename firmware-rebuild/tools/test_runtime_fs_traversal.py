"""FAT cache/LFN materialization and real FindNext/FindClose continuation.

Driver owns three stopped guests, fixed original/module loading and transport.
The factory guest alone runs original FindFirst/FindDir to create actual valid
iterator/heap/cache initial states; those setup calls are not C subject passes.
Only block read/write are fixtures. The original general copy/DMA backend is
executed, never replaced by a result or PC-transfer stub. Logical block models
are generated RAM data; no disk, NAND, physical SD/DMA/device is opened.
Reserve RAM0x2740000..0x2742000,0x2760000..0x2770000 plus standard oracle stack.
"""
from pathlib import Path
import collections,gzip,hashlib,json,random,struct
from test_c_recovery import ROOT,config,STACK,STOP
BASE=0x2760000
SIZE=0xa000
CURSOR=BASE+0x100
OUT=BASE+0x1000
ENTRY=BASE+0x3000
HEAP=0x2740000
HEAP_SIZE=0x2000
HEAP_GLOBALS=0x231a790
SC=0x2308844
CC=0x2308ab0
FC=0x2308af0
FAT_ERROR=0x2308aa0
GLOBALS=0x2308844
GLOBALS_SIZE=0x350
SB=[BASE+0x4000+512*i for i in range(8)]
CB=[BASE+0x6000+2048*i for i in range(4)]
FB=[BASE+0x8000+512*i for i in range(8)]
BLOCK_READ=0x2081e62
BLOCK_WRITE=0x2081ec0
FFBLK=BASE+0x2000
PATH=BASE+0x2800
READY=0x2391888
THRESHOLDS=0x239188c
FAMILY=('native_fs_lfn_checksum','native_fs_lfn_materialize','native_fs_read_directory_sector',
 'native_fs_cluster_to_sector','native_fs_decode_directory_entry','native_fs_read_directory_cluster','native_fs_next_cluster','native_fs_findnext_core','native_fs_findnext_checked','native_fs_findnext','native_fs_findclose_core','native_fs_findclose')
FAMILY_FUNCTIONS=FAMILY
VOID_CONTRACTS=()
EXTRA_EXERCISES=()
EXPECTED_COUNTS={"exercise":{"cases":402,"function_calls":402}}

def w(x):return struct.pack('<I',x&0xffffffff)

def words(*x):return b''.join(w(v)for v in x)

def sector_record(drive,sector,buffer,hits=0,dirty=0):return struct.pack('<hH4I',((drive+32768)&65535)-32768,0x5aa5,sector,buffer,hits,dirty)

def cluster_record(drive,cluster,buffer,hits=0,dirty=0):return struct.pack('<hH3I',((drive+32768)&65535)-32768,cluster,buffer,hits,dirty)

def checksum(raw):
 s=0
 for ch in raw[:11]:s=(((s&1)*128)+(s>>1)+ch)&255
 return s

def lfn(ordinal,sum,seed=65,last=False,attribute=15):
 data=bytearray([0xff]*32);data[0]=ordinal|(64 if last else 0);data[11]=attribute;data[12]=0;data[13]=sum;data[26:28]=b'\0\0'
 encoded=b''.join(struct.pack('<H',(seed+i)&65535)for i in range(13))
 data[1:11]=encoded[:10];data[14:26]=encoded[10:22];data[28:32]=encoded[22:26]
 return bytes(data)

class ReservedRemote:
    """Track this component's own breakpoint changes for exception cleanup."""
    def __init__(self,remote):self.remote=remote;self.active=set()
    def __getattr__(self,name):return getattr(self.remote,name)
    def command(self,text):
        result=self.remote.command(text)
        if result=='OK'and text.startswith(('Z0,','z0,')):
            at=int(text.split(',')[1],16)
            if text.startswith('Z0,'):self.active.add(at)
            else:self.active.discard(at)
        return result
    def close(self):
        for at in tuple(self.active):
            assert self.remote.command(f'z0,{at:x},2')=='OK';self.active.remove(at)

class CacheGuestAdapter:
    """Explicit receiver local to this exercise; no guest/class monkeypatch."""
    def __init__(self,guest,negative):
        self.remote=ReservedRemote(guest.remote)
        self.void_entries=set(getattr(guest,'void_entries',set()))
        try:self.configure(negative)
        except Exception:
            self.remote.close();raise
    def close(self):self.remote.close()
    def configure(self,negative):
      self.negative=set(negative);self.events=[];self.model=None
      for at in self.negative|{BLOCK_READ,BLOCK_WRITE}:assert self.remote.command(f'Z0,{at:x},2')=='OK'
    def block(self,regs):
      op='read'if regs[16]==BLOCK_READ else'write';device,sector,count,buffer=regs[6:10]
      self.model['counters'][op]+=1;ordinal=self.model['counters'][op]
      status=self.model['status'].get((op,ordinal),0);done=count if status!=-1 else self.model['partial'].get((op,ordinal),0)
      assert count<=16,('block count outside fixture domain',count)
      if op=='read':
       data=b''.join(self.model['disk'].get(sector+i,bytes(((sector+i)*17+j*13)&255 for j in range(512)))for i in range(count))
       if done:self.remote.write(buffer,data[:512*min(done,count)])
      else:
       data=self.remote.read(buffer,count*512)
       for i in range(min(done,count)):self.model['disk'][sector+i]=data[512*i:512*(i+1)]
      self.events.append({'operation':op,'device':device,'sector':sector,'count':count,'buffer':hex(buffer),
       'status':status,'completed_sectors':min(done,count),'data_sha256':hashlib.sha256(data).hexdigest()})
      return status&0xffffffff
    def run(self,address,args):
      r=self.remote;before=[0x13579bdf^i*0x01010101 for i in range(21)]
      before[6:10]=list(args[:4])+[0]*(4-len(args[:4]));before[15]=0;before[16]=address;before[17]=0;before[18]=STACK
      extra=args[4:];r.write(STACK,w(STOP)+words(*extra));r.setregs(before);self.events=[]
      for _ in range(128):
       response=r.command('c');assert response.startswith(('T05','S05')),response
       after=r.regs();pc=after[16]
       if pc in self.negative:raise AssertionError('old recovered provider '+hex(pc))
       if pc in {BLOCK_READ,BLOCK_WRITE}:
        after[4]=self.block(after);after[16]=0x27ff020;r.write(0x27ff020,bytes.fromhex('4006'));r.setregs(after);continue
       assert pc==STOP,('unexpected stop',hex(pc));break
      else:raise AssertionError('block fixture stop budget exceeded')
      assert after[:4]==before[:4]and after[15]==0 and after[18]==STACK+4,'normal C33 saved register/SP ABI'
      self.last_regs=after;return None if address in self.void_entries else after[4]

def _exercise(guests,lookup,out,limit=None,iteration_only=False):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);rng=random.Random(9288331);records=[];counts=collections.Counter();sequences=[];bootstrap_records=[];stage="cache"
 def sequence(actions,label,writes=(),disk=None,status=None,partial=None,heap_bytes=HEAP_SIZE,spc=1,cluster_bytes=None,
              cluster_count=65535,fat_kind=1,first_fat=20,second_fat=30,fat_sectors=10,end_cluster=0xfff8,cache=None,
              bootstrap=None,reserve=0,ready=1,root_sectors=2):
  if iteration_only and stage!="iteration":return
  if limit is not None and len(records)>=limit:return
  arena=bytes(rng.getrandbits(8)for _ in range(SIZE));heap=bytes(rng.getrandbits(8)for _ in range(HEAP_SIZE))
  globals=bytearray(rng.getrandbits(8)for _ in range(GLOBALS_SIZE))
  def fix(at,data):globals[at-GLOBALS:at-GLOBALS+len(data)]=data
  fix(0x23088e4,bytes(400))
  fix(0x2308a74,bytes([2]))
  fix(0x2308a8c,w(200));fix(0x2308a9a,struct.pack('<H',root_sectors))
  fix(SC,b''.join(sector_record(0,0,p)for p in SB))
  fix(CC,b''.join(cluster_record(0,0,p)for p in CB))
  fix(FC,b''.join(sector_record(0,0,p)for p in FB))
  for at,value in [(0x2308a76,spc),(0x2308a78,fat_sectors),(0x2308a7c,cluster_bytes if cluster_bytes is not None else spc*512),(0x2308a98,cluster_count),(0x2308aac,end_cluster)]:fix(at,struct.pack('<H',value&65535))
  fix(0x2308a84,w(first_fat));fix(0x2308a88,w(second_fat));fix(0x2308a90,w(100));fix(0x2308a9c,bytes([fat_kind]));fix(FAT_ERROR,w(0x12345678))
  for at,data in cache or():fix(at,data)
  for i,g in enumerate(guests):
   g.remote.write(BASE,arena);g.remote.write(HEAP,heap);g.remote.write(GLOBALS,globals)
   g.remote.write(0x2268278,w(0x76543210));g.remote.write(0x2319a00,bytes(0xb00));g.remote.write(0x2319df8,w(BASE+0xf100))
   for sem in [0x2319ec4+12,0x2319ec4+48]:g.remote.write(sem,words(sem,sem)+bytes([1,1,0xa5,0x5a]))
   g.remote.write(READY,w(ready));g.remote.write(THRESHOLDS,struct.pack('<3H',0xfff8,0xff8,0xfff8))
   g.model={'disk':dict(disk or{}),'status':dict(status or{}),'partial':dict(partial or{}),'counters':collections.Counter()}
   assert g.run(lookup[i]['native_heap_init'],[HEAP+0x100,HEAP+heap_bytes-0x100])==0
   for at,data in writes:g.remote.write(at,data)
  if bootstrap:
   path,attributes=bootstrap;factory=guests[0]
   # Fault counters belong to the tested continuation, not factory setup.
   factory.model['status']={};factory.model['partial']={}
   factory.remote.write(PATH,path+b'\0');factory.remote.write(FFBLK,bytes([0xa5])*544)
   result=factory.run(0x207f1c2,[PATH,FFBLK,attributes&0xffffffff])
   assert result==0,('original FindFirst bootstrap failed',label,hex(result),factory.events)
   handle=struct.unpack('<I',factory.remote.read(FFBLK,4))[0]
   assert HEAP<=handle<HEAP+HEAP_SIZE-268
   raw_handle=factory.remote.read(handle,268)
   event={'label':label,'original_FindFirst_core':'0x207f1c2','path_hex':path.hex(),'attributes':attributes,
    'return':result,'handle':hex(handle),'actual268_byte_iterator':raw_handle.hex(),
    'first_ffblk':factory.remote.read(FFBLK,544).hex(),'block_events':list(factory.events),
    'faults_enabled_during_factory_precondition':False}
   snapshot=[(at,factory.remote.read(at,n))for at,n in [(BASE,SIZE),(HEAP,HEAP_SIZE),(GLOBALS,GLOBALS_SIZE),
    (HEAP_GLOBALS,20),(0x2268278,4),(0x2319ed0,12),(0x2319ef4,12),(READY,10)]]
   for guest in guests[1:]:
    for at,data in snapshot:guest.remote.write(at,data)
   if reserve:
    pressure=[]
    for size in reserve:
     allocated=[guest.run(lookup[i]['native_runtime_malloc'],[size])for i,guest in enumerate(guests)]
     assert allocated[1:]==[allocated[0]]*2 and allocated[0],('pressure allocation failed',size,allocated)
     pressure.append({'bytes':size,'pointer':hex(allocated[0])})
    event['actual_C_heap_pressure_allocations']=pressure
   for guest in guests:
    guest.model['disk']=dict(factory.model['disk']);guest.model['counters'].clear()
    guest.model['status']=dict(status or{});guest.model['partial']=dict(partial or{})
   bootstrap_records.append(event)
  steps=[]
  for name,args in actions:
   if limit is not None and len(records)>=limit:break
   values=[]
   for i,g in enumerate(guests):
    value=g.run(lookup[i][name],[v&0xffffffff for v in args])
    values.append({'return':value,'events':list(g.events),'arena':g.remote.read(BASE,SIZE).hex(),
     'heap':g.remote.read(HEAP,HEAP_SIZE).hex(),'heap_globals':g.remote.read(HEAP_GLOBALS,20).hex(),
     'globals':g.remote.read(GLOBALS,GLOBALS_SIZE).hex(),'runtime_errno':g.remote.read(0x2268278,4).hex(),
     'semaphore1':g.remote.read(0x2319ed0,12).hex(),'semaphore4':g.remote.read(0x2319ef4,12).hex(),
     'readiness_and_threshold_inputs':g.remote.read(READY,10).hex(),
     'disk':{str(k):hashlib.sha256(v).hexdigest()for k,v in sorted(g.model['disk'].items())}})
   if values[1:]!=[values[0]]*2:
    differences=[]
    for i in [1,2]:
     for field in values[0]:
      if values[0][field]==values[i][field]:continue
      row={'guest':i,'field':field}
      if field in ['arena','heap','globals']:
       a,b=map(bytes.fromhex,[values[0][field],values[i][field]]);base={'arena':BASE,'heap':HEAP,'globals':GLOBALS}[field]
       row['bytes']=[{'address':hex(base+j),'factory':a[j],'C':b[j]}for j in range(len(a))if a[j]!=b[j]][:40]
      else:row.update(factory=values[0][field],C=values[i][field])
      differences.append(row)
    (out/'first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,'prior_steps':steps,'differences':differences,'all_values':values},indent=2)+'\n')
    raise AssertionError(name+' '+label+' '+str(differences[:2]))
   counts[name]+=1;records.append({'function':name,'label':label,'ordinal':len(steps),'args':args,'return':values[0]['return'],'events':values[0]['events'],'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
   if stage=='iteration':
    raw=bytes.fromhex(values[0]['arena'])[FFBLK-BASE:FFBLK-BASE+544]
    records[-1]['observed_ffblk']={'handle':hex(struct.unpack_from('<I',raw)[0]),
     'size':struct.unpack_from('<I',raw,4)[0],'attributes':struct.unpack_from('<I',raw,8)[0],
     'drive':struct.unpack_from('<h',raw,16)[0],'name_hex':raw[18:538].split(b'\0')[0].hex(),
     'start_cluster':struct.unpack_from('<I',raw,540)[0]}
   steps.append({'function':name,'args':args,'return':values[0]['return']})
   if len(records)%25==0:print('FAT/LFN/cache native/C three-way PASS',len(records),flush=True)
  if len(actions)>1:sequences.append({'label':label,'steps':steps})
 def one(name,args,label,**kw):sequence([(name,args)],label,**kw)
 # Exercise the sector and DMA-backed cluster-copy paths before broad cases.
 one('native_fs_read_directory_sector',[0,100,OUT],'sector-cold-miss')
 one('native_fs_read_directory_cluster',[0,2,OUT],'cluster-cold-512-byte-DMA-backend')
 for n in range(24):
  raw=bytes(rng.getrandbits(8)for _ in range(32))
  one('native_fs_lfn_checksum',[ENTRY],f'checksum-{n}',writes=[(ENTRY,raw)])
 for first in [0,5,0xe5,0xff]:
  raw=bytes([first])+bytes(rng.getrandbits(8)for _ in range(31))
  for offset in [None,-4,-1,0,1,2,4,16]:
   target=OUT if offset is None else ENTRY+offset
   one('native_fs_decode_directory_entry',[ENTRY,target],f'raw-entry-{first:x}-alias-{offset}',writes=[(ENTRY,raw)])
 for cluster in [0,1,2,3,65535,0x10002,0xffffffff]:
  for spc in [0,1,2,8,255]:
   one('native_fs_cluster_to_sector',[0x12348001,cluster],f'cluster-sector-{cluster:x}-{spc}',spc=spc)
 for slot in [0,3,7]:
  for hits in [0,3,0xffffffff]:
   one('native_fs_read_directory_sector',[0xffff8001,100,OUT],f'sector-hit-ignores-drive-{slot}-{hits}',cache=[(SC+20*slot,sector_record(7,100,SB[slot],hits,1))])
 full=[(SC+20*i,sector_record(i,200+i,SB[i],5,0))for i in range(8)]
 for dirty in [0,1,2]:
  cache=full+[(SC+20*7,sector_record(7,207,SB[7],5,dirty))]
  for status in [{},{('write',1):-1},{('read',1):-1},{('read',1):2}]:
   one('native_fs_read_directory_sector',[1,100,OUT],f'sector-full-last-tie-dirty-{dirty}-status-{status}',cache=cache,status=status)
 for offset in [-2,0,2]:
  one('native_fs_read_directory_sector',[0,100,SB[2]+offset],f'sector-hit-word-copy-alias-{offset}',cache=[(SC+40,sector_record(0,100,SB[2],9,0))])
 sequence([('native_fs_read_directory_sector',[drive,sector,OUT])for drive,sector in [(0,100),(1,101),(2,100),(0,102),(0,103),(0,104),(0,105),(0,106),(0,107),(0,108),(0,100)]],'sector-fill-hit-evict-repeat')
 for cluster in [0,1,2,3,8,9,0x10002,0xffffffff]:
  one('native_fs_read_directory_cluster',[0xffff8001,cluster,OUT],f'cluster-validation-raw-{cluster:x}',cluster_count=8)
 for spc in [1,2]:
  for hits in [0,0xffffffff]:
   one('native_fs_read_directory_cluster',[7,3,OUT],f'cluster-hit-{spc}-{hits}',spc=spc,cache=[(CC+48,cluster_record(2,3,CB[3],hits,1))])
  full_cluster=[(CC+16*i,cluster_record(i,2+i,CB[i],5,0))for i in range(4)]
  for dirty in [0,1,2]:
   cache=full_cluster+[(CC+16,cluster_record(1,4,CB[1],5,dirty))]
   for status in [{},{('write',1):-1},{('read',1):-1},{('read',1):2}]:
    one('native_fs_read_directory_cluster',[1,6,OUT],f'cluster-replace-{spc}-{dirty}-{status}',spc=spc,cache=cache,status=status)
 sequence([('native_fs_read_directory_cluster',[0,c,OUT])for c in [2,4,2,6,4,8,3,5,7,3]],'cluster-parity-fill-hit-replace-dirty')
 # Raw FAT12/16 values and both packed-byte sector/cache paths.
 for kind in [1,0,2,255]:
  for cluster in [0,1,2,3,340,341,342,255,256,65535,0x10002,0xffffffff]:
   one('native_fs_next_cluster',[0xffff8001,cluster],f'FAT-kind-{kind}-raw-{cluster:x}',fat_kind=kind)
 for kind in [1,2]:
  cluster=341 if kind==1 else 256
  first=20+(cluster*3//2//512 if kind==1 else cluster//256)
  cache=[(FC+20*i,sector_record(i,1000+i,FB[i],7,0))for i in range(8)]
  cache+=[(FC+140,sector_record(1,1007,FB[7],7,1))]
  for status in [{},{('write',1):-1},{('write',2):-1},{('read',1):-1},{('read',2):-1}]:
   for mirror in [20,30]:
    one('native_fs_next_cluster',[1,cluster],f'FAT-dirty-{kind}-mirror-{mirror}-status-{status}',fat_kind=kind,cache=cache,status=status,second_fat=mirror)
  one('native_fs_next_cluster',[1,cluster],f'FAT-hit-{kind}',fat_kind=kind,cache=[(FC,sector_record(9,first,FB[0],0xffffffff,1))])
 sequence([('native_fs_next_cluster',[i&1,c])for i,c in enumerate([2,3,340,341,342,800,1600,2400,3200,4000,4800,5600,6400,341])],'FAT12-packed-cross-sector-repeat-cache')
 sequence([('native_fs_next_cluster',[0,c])for c in [2,3,255,256,257,512,768,1024,1280,1536,1792,2048,2304,2]],'FAT16-cache-fill-evict-repeat',fat_kind=2)
 # Build real FAT LFN records; expected output is produced only by CPU bodies.
 short=b'FILE    TXT'+bytes(21);short_sum=checksum(short)
 for n in [1,2,3,16,20]:
  chain=b''.join(lfn(j,short_sum,65+(j-1)*13,last=j==n)for j in range(n,0,-1))+short
  start=ENTRY-32*n
  for alias in [None,ENTRY,ENTRY-32]:
   dest=OUT if alias is None else alias
   one('native_fs_lfn_materialize',[0,1,CURSOR,ENTRY,dest],f'LFN-inline-{n}-alias-{alias}',writes=[(start,chain),(CURSOR,words(100,n*32,99,0xabcdef01))])
 for mutation in ['ordinal','checksum','attribute','no-last','high-attribute','no-previous']:
  chain=bytearray(lfn(1,short_sum,last=True)+short)
  if mutation=='ordinal':chain[0]=0x42
  if mutation=='checksum':chain[13]^=1
  if mutation=='attribute':chain[11]=0x0e
  if mutation=='no-last':chain[0]=1
  if mutation=='high-attribute':chain[11]=0x8f
  one('native_fs_lfn_materialize',[0,1,CURSOR,ENTRY,OUT],f'LFN-invalid-{mutation}',writes=[(ENTRY-32,chain),(CURSOR,words(100,32,0,0xabcdef01))])
 for n in [1,2,16,20]:
  sectors={};remaining=n;which=99
  while remaining:
   data=bytearray([0xe5]*512)
   for position in range(480,-1,-32):
    if not remaining:break
    ordinal=n-remaining+1;data[position:position+32]=lfn(ordinal,short_sum,65+(ordinal-1)*13,last=ordinal==n);remaining-=1
   sectors[which]=bytes(data);which-=1
  for mode in [1,0x101,0,2,0x100]:
   actual=dict(sectors)
   if mode&255!=1:actual={100+(99-2):sectors[99]}
   one('native_fs_lfn_materialize',[0xffff8001,mode,CURSOR,ENTRY,OUT],f'LFN-boundary-{n}-mode-{mode}',writes=[(ENTRY,short),(CURSOR,words(100,0,99,0xabcdef01))],disk=actual)
 for mode in [1,0]:
  previous=99;sector=99 if mode==1 else 100+97
  data=bytearray([0xe5]*512);data[480:512]=lfn(1,short_sum,last=True)
  for status,partial in [({('read',1):-1},{}),({('read',1):-1},{('read',1):1}),({('read',1):2},{})]:
   one('native_fs_lfn_materialize',[0,mode,CURSOR,ENTRY,OUT],f'LFN-ignores-read-status-{mode}-{status}-{partial}',writes=[(ENTRY,short),(CURSOR,words(100,0,previous,0xabcdef01))],disk={sector:bytes(data)},status=status,partial=partial)
  one('native_fs_lfn_materialize',[0,mode,CURSOR,ENTRY,OUT],f'LFN-OOM-{mode}',writes=[(ENTRY,short),(CURSOR,words(100,0,previous,0xabcdef01))],heap_bytes=0x280)
 # Two actual dependent sequences through checksum/materialization/entry decode.
 chain=lfn(1,short_sum,last=True)+short
 sequence([('native_fs_lfn_checksum',[ENTRY]),('native_fs_lfn_materialize',[0,1,CURSOR,ENTRY,OUT]),('native_fs_decode_directory_entry',[ENTRY,OUT+0x300]),('native_fs_lfn_materialize',[0,1,CURSOR,ENTRY,OUT+0x600])],
  'LFN-repeat-and-short-entry-state',writes=[(ENTRY-32,chain),(CURSOR,words(100,32,99,0xabcdef01))])
 stage="iteration"
 def short_record(name,attribute=32,start=2,size=123):
  result=bytearray(32);result[:11]=name;result[11]=attribute
  struct.pack_into('<HHHI',result,22,0x1234,0x5678,start,size);return bytes(result)
 def root_disk(records):
  data=b''.join(records)+bytes(1024-32*len(records));return{200:data[:512],201:data[512:]}
 first=short_record(b'FIRST   TXT');second=short_record(b'SECOND  TXT',size=456)
 third=short_record(b'THIRD   BIN',size=789);deleted=bytes([0xe5])+bytes(31);dot=short_record(b'.          ',16)
 basic=root_disk([first,second,third])
 for api in ['native_fs_findnext_core','native_fs_findnext_checked','native_fs_findnext']:
  sequence([(api,[FFBLK])]*5+[('native_fs_findclose',[FFBLK]),('native_fs_findclose',[FFBLK]),('native_fs_findnext',[FFBLK])],
   'factory-root-continuation-repeat-'+api,disk=basic,bootstrap=(b'\\*',0))
 for initialized in [0,1]:
  for api in ['native_fs_findnext_checked','native_fs_findnext','native_fs_findclose_core','native_fs_findclose']:
   one(api,[FFBLK],f'iterator-null-handle-{api}-ready-{initialized}',writes=[(FFBLK,bytes(544))],ready=initialized)
 for api in ['native_fs_findclose_core','native_fs_findclose']:
  sequence([(api,[FFBLK]),(api,[FFBLK])],'factory-close-live-repeat-'+api,disk=basic,bootstrap=(b'\\*',0))
 for reserve in [[512,6000],[1036,6000]]:
  one('native_fs_findnext',[FFBLK],f'iterator-real-OOM-pressure-{reserve}',disk=basic,bootstrap=(b'\\*',0),reserve=reserve)
 # Real short-name filtering, deleted/dot/volume/directory/LFN exclusions.
 long_short=short_record(b'LONGNA~1TXT',size=900)
 long_entries=[lfn(2,checksum(long_short),78,last=True),lfn(1,checksum(long_short),65)]
 for pattern in [b'\\*.TXT',b'\\*',b'\\S*.TXT']:
  disk=root_disk([first,deleted,dot,short_record(b'VOLUME     ',8),third,*long_entries,long_short,second])
  # S*.TXT bootstrap intentionally finds SECOND last: next must exhaust.
  sequence([('native_fs_findnext',[FFBLK])]*4+[('native_fs_findclose',[FFBLK])],
   'factory-filter-'+pattern.hex(),disk=disk,bootstrap=(pattern,0))
 for status,partial in [({('read',1):-1},{}),({('read',1):-1},{('read',1):1}),({}, {})]:
  disk=root_disk([first]+[deleted]*15+[second,third])
  sequence([('native_fs_findnext',[FFBLK])]*3+[('native_fs_findclose',[FFBLK])],
   'factory-root-cross-sector-media-'+str(status)+str(partial),disk=disk,bootstrap=(b'\\*',0),status=status,partial=partial)
 # Positive real UCS2-to-OEM continuation, plus invalid-checksum short fallback.
 chinese_short=short_record(b'ZHONGW~1TXT',size=0xabcdef)
 units=[0x4e2d,0x6587,46,84,88,84,0]+[0xffff]*6
 for corrupt in [False,True]:
  data=bytearray(lfn(1,checksum(chinese_short),last=True))
  encoded=b''.join(struct.pack('<H',u)for u in units)
  data[1:11]=encoded[:10];data[14:26]=encoded[10:22];data[28:32]=encoded[22:26]
  if corrupt:data[13]^=1
  sequence([('native_fs_findnext',[FFBLK]),('native_fs_findnext',[FFBLK]),('native_fs_findclose',[FFBLK])],
   'factory-Chinese-LFN-wide-positive-corrupt-'+str(corrupt),disk=root_disk([first,bytes(data),chinese_short,second]),bootstrap=(b'\\*.TXT',0))
 # Actual native FindDir/FindFirst creates the subdirectory iterator as fixture.
 directory=short_record(b'DIR        ',16,start=2)
 fat=bytearray(512)
 def set_fat12(cluster,value):
  pos=cluster*3//2
  if cluster&1:fat[pos]=(fat[pos]&15)|((value&15)<<4);fat[pos+1]=(value>>4)&255
  else:fat[pos]=value&255;fat[pos+1]=(fat[pos+1]&240)|((value>>8)&15)
 set_fat12(2,3);set_fat12(3,0xfff)
 sub=root_disk([directory]);sub.update({20:bytes(fat),100:first+deleted*15,101:second+third+bytes(448)})
 sequence([('native_fs_findnext',[FFBLK])]*4+[('native_fs_findclose',[FFBLK]),('native_fs_findclose',[FFBLK])],
  'factory-subdirectory-real-FAT-chain-cross-cluster',disk=sub,bootstrap=(b'\\DIR\\*',0),cluster_count=16)
 return {'case_count':len(records),'function_calls':sum(counts.values()),'per_function':dict(counts),'cases':records,'stateful_sequences':sequences,'original_only_FindFirst_precondition_records':bootstrap_records,
  'scope':{'RAM_heap_metadata_errno_cache_and_block_events_exact':True,'real_C_heap_no_allocation_fixture':True,
   'only_logical_block_read_write_are_fixtures':True,'unrecovered_DMA_copy_backend_not_substituted':True,
   'LFN_fifth_stack_argument_executed':bool(counts['native_fs_lfn_materialize']),'normal_R0_R3_R15_SP_checked':True,'ordinary_volatile_registers_CCR_not_public':True,
   'FindFirst_and_FindDir_remain_original_precondition_only':True,'FindNext_Close_actual_C_subjects':bool(bootstrap_records),'no_NAND_physical_SD_DMA_device_opened':True}}

def exercise(guests,lookup,out):
    assert len(guests)==len(lookup)==3
    adapters=[]
    try:
        for i,guest in enumerate(guests):
            guards={old for n,old in lookup[0].items()if i and n in lookup[i]and lookup[i][n]!=old and lookup[i][n]>=0x2396000}
            if i:
                assert all(n in lookup[i]and lookup[i][n]!=lookup[0][n]for n in FAMILY_FUNCTIONS), 'complete C traversal family required'
                assert {lookup[0][n]for n in FAMILY_FUNCTIONS}<=guards
                assert not guards&{BLOCK_READ,BLOCK_WRITE}, 'block provider is now recovered; replace this interface fixture'
            adapters.append(CacheGuestAdapter(guest,guards))
        result=_exercise(adapters,lookup,out)
        assert result['case_count']==result['function_calls']==402
        assert set(result['per_function'])==set(FAMILY_FUNCTIONS)
        result['scope'].update({'caller_owns_guests_loading_and_transport':True,
            'explicit_local_adapters_no_OracleGuest_or_guest_mutation':True,
            'component_reserves_and_unwinds_its_breakpoints':True,
            'caller_must_not_own_reserved_old_or_block_entry_breakpoints':True,
            'block_fixture_rejected_when_block_provider_already_C':True,
            'factory_only_preconditions_not_counted_as_C_FindFirst_or_FindDir_passes':True})
        return result
    finally:
        for adapter in adapters:adapter.close()
