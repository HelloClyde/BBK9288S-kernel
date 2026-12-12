from fs_stream_oracle_common import *
FAMILY=('native_fs_set_next_cluster', 'native_fs_allocate_cluster', 'native_fs_release_cluster_chain')
def exercise(guests,lookup,out,limit=None):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);rng=random.Random(9288523)
 records=[];counts=collections.Counter();sequences=[];bootstrap_records=[];stage="extra-errors";iteration_only=False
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
    args=[v(steps,guests)if callable(v)else v for v in args]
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
     (out/'openwrite-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,'prior_steps':steps,'differences':differences,'all_values':values},indent=2)+'\n')
     raise AssertionError(name+' '+label+' '+str(differences[:2]))
    if not steps and name in ['native_fs_fopen','native_fs_fopen_core']and len(actions)>1:assert values[0]['return']!=0,('natural open precondition failed',label)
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

 def one(name,args,label,**kw):return sequence([(name,args)],label,**kw)

 def short(name,attr=32,start=4,size=1300):
  data=bytearray(32);data[:11]=name;data[11]=attr;struct.pack_into('<HHHI',data,22,0x4a21,0x5822,start,size);return bytes(data)

 def fat12(mapping):
  data=bytearray(512);data[:3]=bytes.fromhex('f0ffff')
  for c,v in mapping.items():
   at=c*3//2
   if c&1:data[at]=(data[at]&15)|((v&15)<<4);data[at+1]=(v>>4)&255
   else:data[at]=v&255;data[at+1]=(data[at+1]&240)|((v>>8)&15)
  return bytes(data)

 def disk_image():
  return {20:fat12({2:0xfff,4:5,5:6,6:0xfff}),200:short(b'CHILD   TXT')+short(b'DIR        ',16,2,0)+bytes(448),201:bytes(512),
   100:short(b'.          ',16,2,0)+short(b'..         ',16,0,0)+short(b'INNER   TXT',32,4)+bytes(416),
   **{100+c-2:bytes((c*53+i*7)&255 for i in range(512))for c in [4,5,6]}}

 def handle(position=0,length=1300,flags=0x80,last=0,start=4,parent=0,nth=0):
  f=bytearray(80);f[4:36]=short(b'CHILD   TXT',start=start,size=length)
  struct.pack_into('<II4HI',f,36,BUFFER,200,0,parent,nth,last,0x12345678)
  struct.pack_into('<IHH4I',f,56,position,1,flags,0,0,start,1)
  return bytes(f)

 for sub,heap_bytes,expected_errno in [(False,0x220,1),(True,0x450,198)]:
  fn='native_fs_create_subdir_lfn'if sub else'native_fs_create_root_lfn'
  args=[1,PATH,FILE,16]+([WHERE]if sub else[BUFFER,WHERE])
  disk=disk_image();disk[100]=bytes(512)
  steps=one(fn,args,'directory-initialize-allocation-failure-'+str(sub),disk=disk,cluster_count=16,heap_bytes=heap_bytes,
   writes=[(PATH,b'Long Filename.txt\0'),(FILE,handle(flags=1,parent=2,last=2)),(WHERE,words(2 if sub else 200,64,2 if sub else 200,0)),(HINT,struct.pack('<H',7))])
  assert steps[0]['return']==0xffffffff
  assert all(struct.unpack('<I',g.remote.read(FAT_ERROR,4))[0]==expected_errno for g in guests)
 for sub in [False,True]:
  fn='native_fs_create_subdir_short'if sub else'native_fs_create_root_short'
  args=[1,PATH,FILE,16]+([]if sub else[BUFFER])
  disk=disk_image();disk[20]=fat12({c:0xfff for c in range(2,18)})
  steps=one(fn,args,'short-directory-allocation-full-'+str(sub),disk=disk,cluster_count=16,
   writes=[(PATH,b'newdir\0'),(FILE,handle(parent=2,last=2)),(HINT,struct.pack('<H',7))])
  assert steps[0]['return']==0xffffffff
  assert all(struct.unpack('<I',g.remote.read(FAT_ERROR,4))[0]==32 for g in guests)
 for fn in ['native_fs_fopen_core','native_fs_fopen']:
  for mode in [b'r',b'x']:
   steps=one(fn,[PATH,PATH+64],'full-100-handle-slots-before-mode-'+fn+'-'+mode.decode(),
    writes=[(PATH,b'\\CHILD.TXT\0'),(PATH+64,mode+b'\0'),(0x23088e4,words(*([FILE]*100)))])
   assert steps[0]['return']==0
   assert all(struct.unpack('<I',g.remote.read(FAT_ERROR,4))[0]==17 for g in guests)
 steps=one('native_fs_update',[FILE],'clean-update-no-semaphore',writes=[(FILE,handle(flags=0))])
 assert steps[0]['return']==0
 return {'case_count':len(records),'function_calls':sum(counts.values()),'per_function':dict(counts),'cases':records,'stateful_sequences':sequences,'scope':'supplemental exact error/order regressions; actual heap/ROS/FAT/cache/RTC, only block fixture'}

