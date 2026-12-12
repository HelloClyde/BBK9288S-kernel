from pathlib import Path
import collections,gzip,hashlib,json,random,struct
from fs_stream_oracle_common import *
SIZE=0xc000;BUFFER=BASE+0x1800;DEST=BASE+0x3000;HINT=0x2308aa8

def exercise(guests,lookup,out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);rng=random.Random(9288533)
 records=[];counts=collections.Counter();sequences=[];bootstrap_records=[];stage='queries';iteration_only=False;limit=None
 stack_buffers=[]
 def events_for_compare(g,name):
  events=[dict(e)for e in g.events]
  if name=='native_fs_abs_read':
   for e in events:
    pointer=int(e['buffer'],16)
    if STACK-1024<=pointer<STACK:
     assert e['operation']=='read'and e['count']==1
     stack_buffers.append({'function':name,'actual_address':hex(pointer),'canonical':'private-sector-buffer'})
     e['buffer']='private-sector-buffer'
  return events
 def sequence(actions,label,writes=(),disk=None,status=None,partial=None,heap_bytes=HEAP_SIZE,spc=1,cluster_bytes=None,
               cluster_count=32,fat_kind=1,first_fat=20,second_fat=30,fat_sectors=10,end_cluster=0xff8,cache=None,
               bootstrap=None,reserve=0,ready=1,root_sectors=2,heap_pattern=None):
   if iteration_only and stage!="iteration":return
   if limit is not None and len(records)>=limit:return
   arena=bytes(rng.getrandbits(8)for _ in range(SIZE));heap=bytes(rng.getrandbits(8)for _ in range(HEAP_SIZE))
   if heap_pattern is not None:heap=bytes([heap_pattern])*HEAP_SIZE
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
    g.remote.write(0x2308840,w(0));g.remote.write(0x2391878,words(*CWD))
    for at in CWD:g.remote.write(at,bytes([92,0])+bytes(520))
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
    args=[v(steps,guests)if callable(v)else v for v in args]
    if limit is not None and len(records)>=limit:break
    values=[]
    for i,g in enumerate(guests):
     value=g.run(lookup[i][name],[v&0xffffffff for v in args])
     values.append({'return':value,'events':events_for_compare(g,name),'arena':g.remote.read(BASE,SIZE).hex(),
      'heap':g.remote.read(HEAP,HEAP_SIZE).hex(),'heap_globals':g.remote.read(HEAP_GLOBALS,20).hex(),
      'globals':g.remote.read(GLOBALS,GLOBALS_SIZE).hex(),'runtime_errno':g.remote.read(0x2268278,4).hex(),
      'semaphore1':g.remote.read(0x2319ed0,12).hex(),'semaphore4':g.remote.read(0x2319ef4,12).hex(),
      'readiness_and_threshold_inputs':g.remote.read(READY,10).hex(),
      'current_drive':g.remote.read(0x2308840,4).hex(),'cwd_slots':g.remote.read(0x2391878,16).hex(),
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
     (out/'read-query-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,'prior_steps':steps,'differences':differences,'all_values':values},indent=2)+'\n')
     raise AssertionError(name+' '+label+' '+str(differences[:2]))
    if name in ['native_fs_fopen','native_fs_fopen_core']and len(actions)>1:assert values[0]['return']!=0,('natural open precondition failed',label)
    counts[name]+=1;records.append({'function':name,'label':label,'ordinal':len(steps),'args':args,'return':values[0]['return'],'events':values[0]['events'],'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
    if stage=='first':
     raw=bytes.fromhex(values[0]['arena'])[FFBLK-BASE:FFBLK-BASE+544]
     records[-1]['observed_ffblk']={'handle':hex(struct.unpack_from('<I',raw)[0]),
      'size':struct.unpack_from('<I',raw,4)[0],'attributes':struct.unpack_from('<I',raw,8)[0],
      'drive':struct.unpack_from('<h',raw,16)[0],'name_hex':raw[18:538].split(b'\0')[0].hex(),
      'start_cluster':struct.unpack_from('<I',raw,540)[0]}
    steps.append({'function':name,'args':args,'return':values[0]['return']})
    if len(records)%25==0:print('FAT/LFN/cache native/C three-way PASS',len(records),flush=True)
   if len(actions)>1:sequences.append({'label':label,'steps':steps})
   return steps

 def one(name,args,label,**kwargs):return sequence([(name,args)],label,**kwargs)

 def entry(name,attr=32,start=4,size=700):
  data=bytearray(32);data[:11]=name;data[11]=attr;struct.pack_into('<HHHI',data,22,0x4a21,0x5822,start,size);return bytes(data)

 def fat12(mapping):
  raw=bytearray(512);raw[:3]=bytes.fromhex('f0ffff')
  for c,v in mapping.items():
   at=c*3//2
   if c&1:raw[at]=(raw[at]&15)|((v&15)<<4);raw[at+1]=(v>>4)&255
   else:raw[at]=v&255;raw[at+1]=(raw[at+1]&240)|((v>>8)&15)
  return bytes(raw)

 def volume(spc=1,root_sectors=2):
  data_sector=40+root_sectors;bytes_per_cluster=spc*512
  mapping={2:3,3:0xfff,4:5,5:0xfff,6:0xfff,7:0xfff,8:9,9:0xfff,10:0xfff,11:0xfff,12:0xfff}
  disk={20:fat12(mapping),**{i:bytes(512)for i in range(21,40+root_sectors)}}
  root=entry(b'FIRST   TXT')+entry(b'SECOND  BIN',start=6,size=5)+entry(b'DIR        ',16,2,0)+entry(b'EMPTY      ',16,7,0)+entry(b'READONLYTXT',1,12,3)
  disk[40]=root+bytes(512-len(root))
  deleted=bytes([0xe5])+bytes(31)
  payload={2:entry(b'.          ',16,2,0)+entry(b'..         ',16,0,0)+entry(b'CHILD   TXT',start=8)+deleted*(bytes_per_cluster//32-3),
   3:entry(b'TAIL    TXT',start=10,size=3)+bytes(bytes_per_cluster-32),
   7:entry(b'.          ',16,7,0)+entry(b'..         ',16,0,0)+bytes(bytes_per_cluster-64),
   11:entry(b'.          ',16,11,0)+entry(b'..         ',16,2,0)+bytes(bytes_per_cluster-64)}
  for c in range(2,34):
   block=payload.get(c,bytes((c*53+i*7)&255 for i in range(bytes_per_cluster))if c in mapping else bytes(bytes_per_cluster))
   for s in range(spc):disk[data_sector+(c-2)*spc+s]=block[s*512:(s+1)*512]
  return {'disk':disk,'spc':spc,'cluster_count':32,'root_sectors':root_sectors,
   'writes':[(0x2308a8c,w(40)),(0x2308a90,w(data_sector)),(HINT,struct.pack('<H',13))]}

 def amend(base,*,writes=(),disk=None,**kwargs):
  result=dict(base);result['writes']=list(base.get('writes',()))+list(writes)
  if disk is not None:result['disk']={**base.get('disk',{}),**disk}
  result.update(kwargs);return result

 # Positioning reads execute the actual FAT chain or actual file cluster list.
 for spc in [1,2,4]:
  for count in [0,1,2,256,257]:
   one('native_fs_read_cluster',[0,4,count,DEST],'read-cluster-count-'+str((spc,count)),**volume(spc))
 for drive,cluster in [(1,4),(-1,4),(0x10001,4),(2,0x10004)]:
  one('native_fs_read_cluster',[drive,cluster,1,DEST],'read-cluster-widths-'+str((drive,cluster)),**volume())
 for status in [-1,1,-2]:
  one('native_fs_read_cluster',[0,4,1,DEST],'read-cluster-backend-status-'+str(status),**amend(volume(),status={('read',1):status}))
 one('native_fs_read_cluster',[0,4,1,DEST],'read-cluster-not-ready',**amend(volume(),ready=0))
 for spc in [1,2,4]:
  length=spc*512*2+189
  v=volume(spc);v=amend(v,disk={20:fat12({4:5,5:6,6:0xfff})})
  file=bytearray(80);struct.pack_into('<H',file,30,4);struct.pack_into('<I',file,32,length)
  struct.pack_into('<III',file,52,13,77,0x10000);struct.pack_into('<II',file,68,LIST,4)
  points=[(0,0),(0,1),(1,2),(510,7),(511,2),(512,1),(513,900),
   (spc*512-1,3),(spc*512,700),(length-1,99),(length,1),(length+1,1),(0,length+80)]
  for cached in [False,True]:
   fs=bytearray(file);struct.pack_into('<H',fs,62,0x100 if cached else 0)
   for offset,count in points:
    one('native_fs_abs_read',[DEST,offset,count,FILE],
     'absolute-read-'+str((spc,cached,offset,count)),
     **amend(v,writes=[(FILE,bytes(fs)),(LIST,struct.pack('<5H',4,5,6,7,8))]))
  for failed_read in [1,2,3]:
   one('native_fs_abs_read',[DEST,1,length-1,FILE],'absolute-read-failure-'+str((spc,failed_read)),
    **amend(v,writes=[(FILE,bytes(file))],status={('read',failed_read):-1}))
  for target in [FILE+32,FILE+56,LIST]:
   one('native_fs_abs_read',[target,11,1,FILE],'absolute-output-alias-'+str((spc,target)),
    **amend(v,writes=[(FILE,bytes(file)),(LIST,struct.pack('<5H',4,5,6,7,8))]))
  one('native_fs_abs_read',[DEST,0,10,FILE],'absolute-not-ready-'+str(spc),
   **amend(v,writes=[(FILE,bytes(file))],ready=0))
 # Query totals use unsigned16 loop bounds and fixed-volume state, including aliases.
 for kind in [1,2]:
  for count in [0,1,16,32,342,65534,65535]:
   for drive in ([0,255]if count==32 else[1]):
    one('native_fs_get_free',[drive,OUT],'free-scan-'+str((kind,count,drive)),
     **amend(volume(),fat_kind=kind,cluster_count=count))
 for spc in [2,4]:
  one('native_fs_get_free',[17,OUT],'free-sectors-per-cluster-'+str(spc),**volume(spc))
 for target in [0x2308a94,0x2308a70,OUT+1]:
  # OUT+1 is deliberately not used: public diskfree requires four-byte alignment.
  if target&3:continue
  one('native_fs_get_free',[0,target],'free-output-alias-'+hex(target),**volume())
 for failed_read in [1,2]:
  one('native_fs_get_free',[0,OUT],'free-scan-read-failure-'+str(failed_read),
   **amend(volume(),cluster_count=342,status={('read',failed_read):-1}))
 one('native_fs_get_free',[0,OUT],'free-scan-not-ready',**amend(volume(),ready=0))
 # Directory counting really allocates, expands wildcards, enumerates and closes.
 for path in [b'\\',b'\\DIR',b'\\DIR\\',b'\\EMPTY',b'\\MISSING',b'dir',b'B:\\DIR',b'C:\\DIR',b'\\FIRST.TXT']:
  one('native_fs_getfn',[PATH,OUT],'count-directory-'+path.hex(),**amend(volume(),writes=[(PATH,path+b'\0')]))
 for target in [PATH,OUT,0x2308aa0]:
  one('native_fs_getfn',[PATH,target],'count-output-alias-'+hex(target),**amend(volume(),writes=[(PATH,b'\\DIR\0')]))
 one('native_fs_getfn',[PATH,OUT],'count-not-ready',**amend(volume(),writes=[(PATH,b'\\DIR\0')],ready=0))
 one('native_fs_getfn',[PATH,OUT],'count-first-allocation-OOM',
  **amend(volume(),writes=[(PATH,b'x'*250+b'\0')],heap_bytes=0x220))
 for failed_read in [1,2,3]:
  one('native_fs_getfn',[PATH,OUT],'count-read-failure-'+str(failed_read),
   **amend(volume(),writes=[(PATH,b'\\DIR\0')],status={('read',failed_read):-1}))

 # Once-only lifetime chains: allocation changes free count; absolute reading
 # preserves seek state while ordinary fread/fseek and all real providers run.
 opened=lambda steps,guests:next(step['return']for step in reversed(steps)if step['function']=='native_fs_fopen')
 for spc in [1,2]:
  path=b'\\New Long Data File.bin'
  sequence([('native_fs_get_free',[0,OUT]),('native_fs_getfn',[PATH+400,OUT+32]),
   ('native_fs_fopen',[PATH,PATH+300]),('native_fs_fwrite',[DEST,1,1300,opened]),
   ('native_fs_fclose',[opened]),('native_fs_get_free',[0,OUT+64]),('native_fs_getfn',[PATH+400,OUT+96]),
   ('native_fs_fopen',[PATH,PATH+304]),('native_fs_abs_read',[DEST+1800,511,700,opened]),
   ('native_fs_ftell',[opened]),('native_fs_fread',[DEST+2600,1,100,opened]),
   ('native_fs_fseek',[opened,700,0]),('native_fs_abs_read',[DEST+3000,2,63,opened]),
   ('native_fs_ftell',[opened]),('native_fs_fclose',[opened]),('native_fs_flush_cache_core',[])],
   'real-create-query-absolute-seek-chain-'+str(spc),**amend(volume(spc),writes=[(PATH,path+b'\0'),(PATH+300,b'w\0'),(PATH+304,b'r\0'),(PATH+400,b'\\\0')]))
 # Enumerate genuine long/GBK entries across directory sectors/clusters, then
 # repeat the count and free-space query without synthetic iterator results.
 for prefix,text in [(b'\\',b'z'*209+b'.txt'),(b'\\DIR\\',b'\xd6\xd0\xce\xc4 long name.txt')]:
  path=prefix+text
  sequence([('native_fs_fopen',[PATH,PATH+300]),('native_fs_fclose',[opened]),
   ('native_fs_getfn',[PATH+400,OUT]),('native_fs_getfn',[PATH+400,OUT+32]),
   ('native_fs_get_free',[0,OUT+64]),('native_fs_flush_cache_core',[])],
   'long-name-repeat-count-'+path.hex(),**amend(volume(),writes=[(PATH,path+b'\0'),(PATH+300,b'w\0'),(PATH+400,prefix+b'\0')]))
 result={'cases':records,'per_function':dict(counts),'case_count':len(records),'function_calls':sum(counts.values()),
  'stateful_sequences':sequences,'stack_buffer_observations':stack_buffers,
  'scope':{'three_actual_guests':True,'real_FAT_cache_heap_ROS_integer_names_stream_providers':True,
   'only_block_interface_fixture':True,'stack_sector_buffer_address_only_normalized':True,'no_NAND_or_SD_device':True}}
 with gzip.open(out/'cases.json.gz','wt',encoding='utf-8')as f:json.dump(records,f)
 (out/'query-validation.json').write_text(json.dumps({k:v for k,v in result.items()if k!='cases'},indent=2)+'\n')
 return result
