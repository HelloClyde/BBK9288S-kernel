from fs_stream_oracle_common import *
FAMILY=('native_fs_set_next_cluster', 'native_fs_allocate_cluster', 'native_fs_release_cluster_chain')
def exercise(guests,lookup,out,limit=None):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);rng=random.Random(9288523)
 records=[];counts=collections.Counter();sequences=[];bootstrap_records=[];stage='FAT';iteration_only=False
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
     (out/'fat-mutation-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,'prior_steps':steps,'differences':differences,'all_values':values},indent=2)+'\n')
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
 def fs(kind,mapping,sectors=8):
  data=bytearray(sectors*512)
  for cluster,value in mapping.items():
   if kind==1:
    at=cluster*3//2
    if cluster&1:data[at]=(data[at]&15)|((value&15)<<4);data[at+1]=(value>>4)&255
    else:data[at]=value&255;data[at+1]=(data[at+1]&240)|((value>>8)&15)
   else:struct.pack_into('<H',data,cluster*2,value&65535)
  return{20+i:bytes(data[i*512:(i+1)*512])for i in range(sectors)}
 tests=[(1,2,0),(1,3,0xabc),(1,340,0xffff),(1,341,0x123),(1,682,0xdef),(1,683,0x321),(1,1023,0xff8),(1,0,7),(1,1,7),(1,1024,7),(1,0x10002,0x10001),
  (2,2,0),(2,255,0xffff),(2,256,0x1234),(2,511,0xabcd),(2,512,0x9876),(2,1023,0xffff),(2,1024,1),(2,0x10002,0x12345)]
 for kind,cluster,value in tests:
  for hit in [False,True]:
   actual=cluster&65535;position=actual*3//2 if kind==1 else actual*2;sector=20+position//512
   disk=fs(kind,{actual:0x567 if kind==1 else 0x5678},sectors=max(8,position//512+1))
   kw={'disk':disk,'cluster_count':1022,'fat_kind':kind,'end_cluster':0xff8 if kind==1 else 0xfff8}
   if hit:kw.update(cache=[(FC+60,sector_record(7,sector,FB[3],0xffffffff,0xa5))],writes=[(FB[3],disk[sector])])
   steps=sequence([('native_fs_set_next_cluster',[0x10001,cluster,value]),('native_fs_next_cluster',[1,cluster]),('native_fs_flush_FAT',[])],
    'set-lookup-flush-'+str((kind,cluster,value,hit)),**kw)
   if steps is not None:
    valid=2<=actual<1024;expected=(value&0xfff)if kind==1 else(value&65535)
    assert steps[0]['return']==(0 if valid else 0xffffffff),steps
    assert steps[1]['return']==(expected if valid else kw['end_cluster']),steps
 for kind in [1,2]:
  # FAT12 marks metadata first; FAT16 modifies its word first. These valid
  # mapped scalar aliases distinguish the two real original orderings.
  cluster=2;position=cluster*3//2 if kind==1 else cluster*2;target=FC+16 if kind==1 else FC+12
  one('native_fs_set_next_cluster',[0,cluster,0xabcd],'metadata-alias-order-'+str(kind),fat_kind=kind,cluster_count=32,
   cache=[(FC,sector_record(3,20,target-position,0x12345678,0xa5))])
  if limit is None or len(records)<limit:
   field=FC+16 if kind==1 else FC+12;expected=0xbcd if kind==1 else 0x1234abce
   assert all(struct.unpack('<I',g.remote.read(field,4))[0]==expected for g in guests)
 for kind,cluster in [(1,341),(1,682),(2,256)]:
  for failure in [('write',1),('write',2),('read',1),('read',2)]:
   cache=[(FC+20*i,sector_record(i,50+i,FB[i],1,1))for i in range(8)]
   one('native_fs_set_next_cluster',[0,cluster,0xabcd],'dirty-victim-failure-'+str((kind,cluster,failure)),
    cache=cache,fat_kind=kind,cluster_count=1022,disk=fs(kind,{}),status={failure:-1},partial={failure:1})
 for hint,free in [(2,2),(2,5),(9,9),(9,2),(0,2),(1,9),(0xffff,5),(2,None)]:
  end=0xff8;mapping={i:(0 if i==free else end)for i in range(2,10)}
  steps=one('native_fs_allocate_cluster',[1],'allocate-circular-'+str((hint,free)),cluster_count=8,disk=fs(1,mapping),writes=[(HINT,struct.pack('<H',hint))])
  if steps is not None:assert steps[0]['return']==(free or 0)if hint in [2,9,0xffff]else True,steps
 # The factory allocator intentionally returns the found cluster even when
 # marking it end-of-chain fails during the second FAT12 sector reload.
 cache=[(FC+20*i,sector_record(i,100+i,FB[i],0xffffffff,0))for i in range(8)]
 steps=one('native_fs_allocate_cluster',[0],'allocate-ignores-mark-error-cross-sector',cluster_count=600,
  disk=fs(1,{}),cache=cache,status={('read',4):-1},writes=[(HINT,struct.pack('<H',341))])
 if steps is not None:assert steps[0]['return']==341 and all(struct.unpack('<I',g.remote.read(FAT_ERROR,4))[0]==197 for g in guests),steps
 for kind in [1,2]:
  end=0xff8 if kind==1 else 0xfff8
  for start in [0,1,4,10,end]:
   steps=sequence([('native_fs_release_cluster_chain',[0,start]),('native_fs_next_cluster',[0,4]),('native_fs_flush_FAT',[])],
    'release-chain-'+str((kind,start)),cluster_count=8,fat_kind=kind,end_cluster=end,disk=fs(kind,{4:5,5:6,6:end}))
   if steps is not None:
    expected=end if start>=end else 10 if start<=1 or start>=10 else end
    assert steps[0]['return']==expected,steps
  one('native_fs_release_cluster_chain',[0,4],'release-invalid-next-'+str(kind),cluster_count=8,fat_kind=kind,end_cluster=end,disk=fs(kind,{4:10}))
 return {'case_count':len(records),'function_calls':sum(counts.values()),'per_function':dict(counts),'cases':records,'stateful_sequences':sequences,
  'scope':{'FAT12_FAT16_real_mutation_and_allocate_release':True,'existing_next_cache_flush_helpers_real_C':True,
  'nibble_cross_sector_dirty_writeback_alias_order_partial_failure_and_hint_wrap':True,'allocator_mark_error_return_preserved':True,
  'all_RAM_heap_cache_globals_sem_events_disk_returns_compared':True,'only_block_read_write_interface_fixture':True,
  'remaining_open_write_create19_not_yet_claimed':True,'no_NAND_physical_device':True}}

