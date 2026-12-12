from fs_stream_oracle_common import *
FAMILY=('native_fs_fread_core', 'native_fs_fread', 'native_fs_fseek')
def exercise(guests,lookup,out,limit=None):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);rng=random.Random(9288523)
 records=[];counts=collections.Counter();sequences=[];bootstrap_records=[];stage='read';iteration_only=False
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
     (out/'stream-read-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,'prior_steps':steps,'differences':differences,'all_values':values},indent=2)+'\n')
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
   return steps

 def one(name,args,label,**kw):return sequence([(name,args)],label,**kw)
 def short(name,attribute=32,start=4,size=1300):
  data=bytearray(32);data[:11]=name;data[11]=attribute;struct.pack_into('<HHHI',data,22,0x4a21,0x5822,start,size);return bytes(data)
 def fat12(mapping):
  data=bytearray(512);data[:3]=bytes.fromhex('f0ffff')
  for cluster,value in mapping.items():
   at=cluster*3//2
   if cluster&1:data[at]=(data[at]&15)|((value&15)<<4);data[at+1]=(value>>4)&255
   else:data[at]=value&255;data[at+1]=(data[at+1]&240)|((value>>8)&15)
  return bytes(data)
 def fixture(length=1300,position=0,flags=0,empty=1,spc=1):
  cluster=0 if not length else 4+position//(spc*512)
  f=bytearray(80);f[4:36]=short(b'CHILD   TXT',start=4 if length else 0,size=length)
  struct.pack_into('<II4HI',f,36,BUFFER,200,0,0,0,0x5aa5,0x12345678)
  struct.pack_into('<IHH4I',f,56,position,1,flags,0xcafebabe,LIST,cluster,empty)
  disk={20:fat12({2:0xfff,4:5,5:6,6:0xfff})}
  for c in [4,5,6]:
   payload=bytes((c*53+i*7)&255 for i in range(spc*512));start=100+(c-2)*spc
   for s in range(spc):disk[start+s]=payload[s*512:(s+1)*512]
  loaded=b''.join(disk.get(100+(cluster-2)*spc+s,bytes(512))for s in range(spc))
  writes=[(FILE,bytes(f)),(LIST,struct.pack('<6H',4,5,6,0xfff,0xfff,0xfff)),(BUFFER,loaded),(0x23088e4,w(FILE))]
  return {'disk':disk,'writes':writes,'spc':spc,'cluster_bytes':spc*512,'cluster_count':16}
 for name in ['native_fs_fread_core','native_fs_fread']:
  for length,position,size,count in [(1,0,1,1),(513,0,1,513),(1300,0,3,600),(1536,0,1,1536),(1300,510,7,100),(1300,512,16,60),(1300,1023,4,500),(0,0,1,1)]:
   for flags in [0,0x100]:
    for empty in ([1]if not length else[0,1]):
     steps=one(name,[DEST,size,count,FILE],name+'-read-'+str((length,position,size,count,flags,empty)),**fixture(length,position,flags,empty))
     if steps is not None:
      expected=0 if not length else count-((size*count-min(size*count,length-position))//size)
      assert steps[0]['return']==expected,('read count',steps,expected)
  for size,count in [(0,100),(1,0),(0x80000000,2),(0x10000,0x10000)]:
   one(name,[0,size,count,0],'zero-product-null-'+str((name,size,count)))
  for flags in [0x2000,0x2100,0xffff]:
   steps=one(name,[DEST,1,10,FILE],name+'-EOF-guard-'+hex(flags),**fixture(flags=flags));assert steps is None or steps[0]['return']==0
  for flags in [0,0x100]:
   sequence([(name,[DEST,3,180,FILE]),('native_fs_ftell',[FILE]),('native_fs_feof',[FILE]),('native_fs_fseek',[FILE,0,0]),(name,[DEST+100,7,200,FILE]),('native_fs_feof',[FILE]),(name,[DEST,1,1,FILE])],
    'stateful-read-seek-read-'+str((name,flags)),**fixture(flags=flags))
   for partial in [0,1]:
    fault=2 if flags&0x100 else 3
    steps=sequence([(name,[DEST,1,800,FILE]),(name,[DEST+800,1,20,FILE])],
     'next-cluster-read-fail-stale-buffer-'+str((name,flags,partial)),status={('read',fault):-1},partial={('read',fault):partial},**fixture(flags=flags))
    assert steps is None or [x['return']for x in steps]==[512,20],steps
  for partial in [0,1]:
   steps=one(name,[DEST,1,20,FILE],name+'-initial-read-fail-'+str(partial),status={('read',1):-1},partial={('read',1):partial},**fixture())
   assert steps is None or steps[0]['return']==0
  # Valid buffer/target overlap, including writes through the live handle.
  for destination in [BUFFER,BUFFER+2,FILE+4]:
   one(name,[destination,1,32,FILE],name+'-output-alias-'+hex(destination),**fixture())
  for spc in [2]:
   one(name,[DEST,5,600,FILE],name+'-1024-byte-cluster',**fixture(length=2600,spc=spc))
 one('native_fs_fread',[0,1,1,0],'unready-public-read-null',ready=0)
 for flags in [0,0x100]:
  for previous in [0,500,1100]:
   for whence,offset in [(0,0),(0,511),(0,512),(0,1536),(0,-1),(1,-511),(1,3),(1,1024),(2,0),(2,-1),(2,-1300),(2,-1301),(3,123),(-1,0)]:
    steps=one('native_fs_fseek',[FILE,offset,whence],'seek-'+str((flags,previous,whence,offset)),**fixture(position=previous,flags=flags))
    if steps is not None:
     p=offset if whence==0 else previous+offset if whence==1 else 1300+offset
     expected=0xffffffff if whence not in [0,1,2]else min(p&0xffffffff,1300)
     assert steps[0]['return']==expected,('seek returned final position',steps,expected)
 one('native_fs_fseek',[0,1,0],'unready-seek-null',ready=0)
 # Correct directory/data separation: DIR cluster2 ->sector100, CHILD cluster4
 # ->sector102. The previous attributes fixture placed the directory at102 and
 # only compared failure. Here all intended positive stages are asserted.
 disk=fixture()['disk'];disk[200]=short(b'DIR        ',16,start=2,size=0)+bytes(480);disk[201]=bytes(512)
 disk[100]=short(b'CHILD   TXT',start=4)+short(b'.          ',16,start=2,size=0)+bytes(448)
 steps=sequence([('native_fs_chdir',[PATH]),('native_fs_getcwd',[OUT,260]),('native_fs_stat',[PATH+64,OUT+600]),('native_fs_findfirst',[PATH+128,0,FFBLK]),('native_fs_findnext',[FFBLK]),('native_fs_findclose',[FFBLK])],
  'coherent-positive-C-chdir-stat-First-chain',disk=disk,cluster_count=16,
  writes=[(PATH,b'\\DIR\0'),(PATH+64,b'CHILD.TXT\0'),(PATH+128,b'*\0')])
 if steps is not None:assert [steps[i]['return']for i in [0,2,3,4,5]]==[0,0,0,0xffffffff,0],steps
 return {'case_count':len(records),'function_calls':sum(counts.values()),'per_function':dict(counts),'cases':records,'stateful_sequences':sequences,
  'scope':{'read3_are_actual_C_subjects':set(FAMILY)<=set(counts),'manual_valid80byte_handles':True,'actual_FAT12_cache_heap_ROS_string_and_copy_providers':True,
  'natural_positive_chdir_stat_First_chain_explicitly_asserted':True,'only_logical_block_interface_fixtures':True,
  'real_RTC_backend_with_equal_virtual_clock_and_real_C_provider_CALL_relocation':True,'full_RAM_heap_cache_filetable_CWD_errno_sem_events_returns_compared':True,
  'normal_R0_R3_R15_SP_checked':True,'stream_open_write_create_allocate22_still_pending':True,'physical_device_or_NAND_opened':False}}

