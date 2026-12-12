from fs_stream_oracle_common import *
FAMILY=('native_fs_ftell', 'native_fs_feof', 'native_fs_ferror', 'native_fs_clearerr', 'native_fs_cluster_is_open', 'native_fs_stat_core', 'native_fs_stat_file', 'native_fs_packed_time', 'native_fs_stat', 'native_fs_access_core', 'native_fs_access', 'native_fs_read_clock_record')
SIZE=0xc000
def _exercise(guests,lookup,out,limit=None):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);rng=random.Random(9288523)
 records=[];counts=collections.Counter();sequences=[];bootstrap_records=[];stage='first';iteration_only=False
 def sequence(actions,label,writes=(),disk=None,status=None,partial=None,heap_bytes=HEAP_SIZE,spc=1,cluster_bytes=None,
               cluster_count=65535,fat_kind=1,first_fat=20,second_fat=30,fat_sectors=10,end_cluster=0xff8,cache=None,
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
    if limit is not None and len(records)>=limit:break
    values=[]
    for i,g in enumerate(guests):
     value=g.run(lookup[i][name],[v&0xffffffff for v in args])
     values.append({'return':value,'events':list(g.events),'arena':g.remote.read(BASE,SIZE).hex(),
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
     (out/'attributes-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,'prior_steps':steps,'differences':differences,'all_values':values},indent=2)+'\n')
     raise AssertionError(name+' '+label+' '+str(differences[:2]))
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

 def one(name,args,label,**kw):sequence([(name,args)],label,**kw)
 def short(name,attr=32,cluster=2,size=123,time=0x4a21,date=0x5822):
  data=bytearray(32);data[:11]=name;data[11]=attr
  struct.pack_into('<HH',data,14,time^0x123,date);struct.pack_into('<HHHI',data,22,time,date,cluster,size)
  return bytes(data)
 def sectors(entries,start=200):
  raw=(b''.join(entries)+bytes(1024))[:1024];return{start:raw[:512],start+1:raw[512:]}
 first_entry=short(b'FIRST   TXT');directory=short(b'DIR        ',16);readonly=short(b'READONLYTXT',1)
 root=sectors([first_entry,directory,readonly,short(b'SECOND  BIN',size=0xffffffff)])
 sub=dict(root);sub.update(sectors([short(b'CHILD   TXT',size=0x1234),short(b'.          ',16)],start=102))
 sub[20]=bytes.fromhex('f0ffffffffff')+bytes(506)
 for name in ['native_fs_stat','native_fs_stat_core']:
  for path in [b'\\',b'/',b'FIRST.TXT',b'\\FIRST.TXT',b'A:\\FIRST.TXT',b'B:\\FIRST.TXT',b'\\DIR',b'\\DIR\\CHILD.TXT',b'\\MISSING',b'C:\\FIRST.TXT',b'*.TXT',b'']:
   one(name,[PATH,OUT],name+'-'+path.hex(),disk=sub,cluster_count=16,writes=[(PATH,path+b'\0')])
  for heap_bytes in [0x280,0x480,0x680,0x880,0xa80]:
   one(name,[PATH,OUT],name+'-OOM-'+hex(heap_bytes),disk=sub,cluster_count=16,heap_bytes=heap_bytes,writes=[(PATH,b'\\DIR\\CHILD.TXT\0')])
  for partial in [{},{('read',1):1}]:
   one(name,[PATH,OUT],name+'-read-error-'+str(partial),disk=root,status={('read',1):-1},partial=partial,heap_pattern=0,writes=[(PATH,b'\\FIRST.TXT\0')])
 for ready in [0,1]:
  for args in [[0,OUT],[PATH,0],[0,0]]:one('native_fs_stat',args,'null-stat-'+str(ready)+'-'+str(args),ready=ready)
 # Output aliases preserve the native read/write order into the live FAT_FILE.
 for attr in [0,16,32,0xff]:
  f=bytearray(80);f[4:36]=short(b'FIRST   TXT',attr,size=0xfedcba98);struct.pack_into('<h',f,60,1)
  for offset in [0,4,8,16,40]:
   one('native_fs_stat_file',[FILE,FILE+offset],'stat-file-alias-'+str(attr)+'-'+str(offset),writes=[(FILE,bytes(f))])
  one('native_fs_stat_file',[FILE,OUT],'stat-file-separate-'+str(attr),writes=[(FILE,bytes(f))])
 one('native_fs_stat_file',[0,OUT],'stat-file-null')
 # Date conversion uses all month positions, leap and non-leap centuries and raw
 # signed16 operands. Months13..15 index outside the native local12-byte table.
 dates=[((y-1980)<<9)|(m<<5)|d for y,m,d in [(1980,1,1),(1980,2,29),(1999,12,31),(2000,2,29),(2000,3,1),(2001,3,1),(2100,2,28),(2100,3,1),(2104,2,29),(2107,12,31)]]
 dates += [(44<<9)|(m<<5)|min(28,m+1)for m in range(13)]
 for i,date in enumerate(dates):
  for time in [0,0xffff if i%2 else 0x7bef]:one('native_fs_packed_time',[time,date],'packed-edge-'+str(i)+'-'+hex(time))
 for i in range(32):
  date=(rng.randrange(128)<<9)|(rng.randrange(1,13)<<5)|rng.randrange(1,32)
  one('native_fs_packed_time',[rng.getrandbits(32),date|rng.getrandbits(16)<<16],'packed-random-'+str(i))
 one('native_fs_read_clock_record',[OUT],'real-RTC-record')
 # Open-table policy compares start-cluster only, even across drives/names/owners.
 for slot,drive,target in [(0,0,0),(99,1,1),(31,0,1),(63,0xffff,0xffff),(None,0,0)]:
  f=bytearray(80);struct.pack_into('<H',f,30,target);other=bytearray(80);struct.pack_into('<H',other,30,drive)
  writes=[(FILE,bytes(f)),(FILE+128,bytes(other))]
  if slot is not None:writes.append((0x23088e4+slot*4,w(FILE+128)))
  one('native_fs_cluster_is_open',[FILE],'cluster-query-'+str((slot,drive,target)),writes=writes)
 one('native_fs_cluster_is_open',[0],'cluster-query-null')
 for path in [b'\\',b'/',b'FIRST.TXT',b'\\DIR\\CHILD.TXT',b'READONLY.TXT',b'\\MISSING']:
  for mode in [0,2,4,6,-1]:
   open_file=bytearray(80);struct.pack_into('<h',open_file,60,0)
   for name in ['native_fs_access','native_fs_access_core']:
    one(name,[PATH,mode],'access-'+name+'-'+path.hex()+'-'+str(mode),disk=sub,cluster_count=16,
     writes=[(PATH,path+b'\0'),(FILE,bytes(open_file)),(0x23088e4+396,w(FILE))])
 for name in ['native_fs_access','native_fs_access_core']:
  one(name,[PATH,2],name+'-OOM',heap_bytes=0x280,writes=[(PATH,b'FIRST.TXT\0')])
 one('native_fs_access',[0,0],'access-unready-null',ready=0)
 for position,size,flags in [(0,0,0),(1,2,0xffff),(2,2,0x1000),(0x80000000,0x7fffffff,0x8000),(0xffffffff,0xfffffffe,0x3000),(0x12345678,0x87654321,0xefff)]:
  f=bytearray(rng.getrandbits(8)for _ in range(80));struct.pack_into('<I',f,32,size);struct.pack_into('<I',f,56,position);struct.pack_into('<H',f,62,flags)
  sequence([(n,[FILE])for n in ['native_fs_ftell','native_fs_feof','native_fs_ferror','native_fs_clearerr','native_fs_ferror']],
   'stateful-handle-'+str((position,size,flags)),writes=[(FILE,bytes(f))])
 for name in ['native_fs_ftell','native_fs_feof','native_fs_ferror','native_fs_clearerr']:
  one(name,[0],'handle-unready-null-'+name,ready=0)
 # Natural path->stat->FindDir chain, then actual enumeration using changed CWD.
 sequence([('native_fs_chdir',[PATH]),('native_fs_getcwd',[OUT,260]),('native_fs_stat',[PATH+64,OUT+600]),
  ('native_fs_findfirst',[PATH+128,0,FFBLK]),('native_fs_findnext',[FFBLK]),('native_fs_findclose',[FFBLK])],
  'path-stat-enumeration-natural-C-chain',disk=sub,cluster_count=16,
  writes=[(PATH,b'\\DIR\0'),(PATH+64,b'CHILD.TXT\0'),(PATH+128,b'*\0')])
 return {'case_count':len(records),'function_calls':sum(counts.values()),'per_function':dict(counts),'cases':records,'stateful_sequences':sequences,
  'scope':{'all12_actual_C_subjects':set(FAMILY)<=set(counts),'full_RAM_heap_cache_CWD_errno_semaphore_block_events_compared':True,
  'normal_R0_R3_R15_SP_checked':True,'only_logical_block_calls_stubbed':True,'real_original_RTC_backend_executes':True,
  'RTC_clock_vm_base_initialized_by_driver':True,'native_RTC_calls_actual_recovered_C_providers':True,'physical_device_or_NAND_opened':False}}


def _exercise_extra(guests,lookup,out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);rng=random.Random(9288523)
 records=[];counts=collections.Counter();sequences=[];bootstrap_records=[];stage='extra';iteration_only=False;limit=None
 def sequence(actions,label,writes=(),disk=None,status=None,partial=None,heap_bytes=HEAP_SIZE,spc=1,cluster_bytes=None,
               cluster_count=65535,fat_kind=1,first_fat=20,second_fat=30,fat_sectors=10,end_cluster=0xff8,cache=None,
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
    if limit is not None and len(records)>=limit:break
    values=[]
    for i,g in enumerate(guests):
     value=g.run(lookup[i][name],[v&0xffffffff for v in args])
     values.append({'return':value,'events':list(g.events),'arena':g.remote.read(BASE,SIZE).hex(),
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
     (out/'attributes-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,'prior_steps':steps,'differences':differences,'all_values':values},indent=2)+'\n')
     raise AssertionError(name+' '+label+' '+str(differences[:2]))
    counts[name]+=1;records.append({'function':name,'label':label,'ordinal':len(steps),'args':args,'return':values[0]['return'],'events':values[0]['events'],'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
    if name=='native_fs_read_clock_record':records[-1]['observed_RTC_words']=list(struct.unpack('<7H',bytes.fromhex(values[0]['arena'])[OUT-BASE:OUT-BASE+14]))
    if stage=='first':
     raw=bytes.fromhex(values[0]['arena'])[FFBLK-BASE:FFBLK-BASE+544]
     records[-1]['observed_ffblk']={'handle':hex(struct.unpack_from('<I',raw)[0]),
      'size':struct.unpack_from('<I',raw,4)[0],'attributes':struct.unpack_from('<I',raw,8)[0],
      'drive':struct.unpack_from('<h',raw,16)[0],'name_hex':raw[18:538].split(b'\0')[0].hex(),
      'start_cluster':struct.unpack_from('<I',raw,540)[0]}
    steps.append({'function':name,'args':args,'return':values[0]['return']})
    if len(records)%25==0:print('FAT/LFN/cache native/C three-way PASS',len(records),flush=True)
   if len(actions)>1:sequences.append({'label':label,'steps':steps})

 def one(name,args,label,**kw):sequence([(name,args)],label,**kw)
 entry=bytearray(32);entry[:11]=b'FIRST   TXT';entry[11]=32
 struct.pack_into('<HHHI',entry,22,0x4a21,0x5822,2,123)
 disk={200:bytes(entry)+bytes(480),201:bytes(512)}
 one('native_fs_read_clock_record',[OUT],'observed-real-RTC-14bytes')
 for mode,cluster,drive in [(0,2,1),(2,2,1),(6,2,1),(4,2,1),(2,3,0),(6,3,0)]:
  opened=bytearray(80);struct.pack_into('<H',opened,30,cluster);struct.pack_into('<H',opened,60,drive)
  for name in ['native_fs_access','native_fs_access_core']:
   one(name,[PATH,mode],'opened-cluster-mode-'+str((name,mode,cluster,drive)),disk=disk,
    writes=[(PATH,b'FIRST.TXT\0'),(FILE,bytes(opened)),(0x23088e4+396,w(FILE))])
 entry[11]=1
 one('native_fs_access',[PATH,2],'readonly-bit-is-not-write-permission-check',disk={200:bytes(entry)+bytes(480),201:bytes(512)},writes=[(PATH,b'FIRST.TXT\0')])
 for offset in [0,2]:
  one('native_fs_stat',[PATH,PATH+offset],'public-stat-output-alias-original-path-'+str(offset),disk=disk,writes=[(PATH,b'FIRST.TXT\0')])
 return {'case_count':len(records),'function_calls':sum(counts.values()),'per_function':dict(counts),'cases':records,'stateful_sequences':sequences,
  'scope':{'cross_drive_same_start_cluster_is_busy':True,'different_start_cluster_is_not_busy':True,
   'readonly_DOS_bit_does_not_reject_write_mode':True,'public_stat_output_can_alias_original_path_after_normalization':True,
   'actual_real_RTC_record_preserved':True,'only_logical_block_calls_stubbed':True,'all_RAM_events_returns_compared':True}}

