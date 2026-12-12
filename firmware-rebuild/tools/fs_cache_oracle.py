from fs_stream_oracle_common import *
FAMILY=('native_fs_write_directory_sector', 'native_fs_encode_directory_entry', 'native_fs_flush_cache_core', 'native_fs_reset_directory_cache', 'native_fs_flush_cache', 'native_fs_refresh_cache', 'native_fs_update_file_entry', 'native_fs_flush_directory_sectors', 'native_fs_reset_cluster_cache', 'native_fs_reload_FAT_cache', 'native_fs_write_directory_cluster', 'native_fs_flush_clusters', 'native_fs_flush_FAT')
SIZE=0xc000
def _exercise(guests,lookup,out,limit=None):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);rng=random.Random(9288523)
 records=[];counts=collections.Counter();sequences=[];bootstrap_records=[];stage='writeback';iteration_only=False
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
     (out/'writeback-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,'prior_steps':steps,'differences':differences,'all_values':values},indent=2)+'\n')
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
 def sc(i,sector,hits=0,dirty=0,drive=0):return(SC+20*i,sector_record(drive,sector,SB[i],hits,dirty))
 def cc(i,cluster,hits=0,dirty=0,drive=0):return(CC+16*i,cluster_record(drive,cluster,CB[i],hits,dirty))
 def fc(i,sector,hits=0,dirty=0,drive=0):return(FC+20*i,sector_record(drive,sector,FB[i],hits,dirty))
 for source in [b'',b'A',b'ABCDEFGH',b'\xe5BC',b'abc\0defg']:
  entry=bytearray(range(32));entry[:8]=source.ljust(8,b'\0');entry[8:11]=b'X\0Y'
  for offset in [0,2,4,8,-4,32]:
   one('native_fs_encode_directory_entry',[ENTRY,ENTRY+offset],'encode-alias-'+source.hex()+'-'+str(offset),writes=[(ENTRY,bytes(entry))])
 for sector in [0,200,0xffffffff]:
  for source in [OUT,SB[0],SB[0]+2]:
   sequence([('native_fs_write_directory_sector',[0x10001,sector,source]),('native_fs_flush_directory_sectors',[])],
    'sector-free-hit-'+str((sector,source)),writes=[(OUT,bytes((i*7+3)&255 for i in range(512)))])
 for dirty in [0,1,2,0xffffffff]:
  for fail in [False,True]:
   cache=[sc(i,100+i,hits=7,dirty=dirty,drive=i+1)for i in range(8)]
   one('native_fs_write_directory_sector',[3,200,OUT],'sector-victim-last-tie-'+str((dirty,fail)),cache=cache,
    status={('write',1):-1}if fail else{})
 for cluster in [0,1,2,3,17,18,0xffff,0x10002]:
  sequence([('native_fs_write_directory_cluster',[0x10001,cluster,OUT]),('native_fs_flush_clusters',[])],
   'cluster-free-boundaries-'+hex(cluster),cluster_count=16)
 for cluster in [2,3]:
  bank=cluster&1
  for hit in [True,False]:
   for dirty in [0,1,2]:
    cache=[cc(2*bank,cluster if hit else cluster+2,hits=0xffffffff,dirty=dirty,drive=7),cc(2*bank+1,cluster+4,hits=0xffffffff,dirty=dirty,drive=8)]
    for fail in [False,True]:
     one('native_fs_write_directory_cluster',[2,cluster,OUT],'cluster-hit-victim-'+str((cluster,hit,dirty,fail)),cache=cache,cluster_count=32,
      status={('write',1):-1}if fail else{})
 # Flushes ignore tags other than1, clear each committed record only after its
 # final write, and preserve remaining dirty records on first failure.
 full=[sc(i,200+i,hits=11,dirty=1 if i%2==0 else 2,drive=5)for i in range(8)]
 full += [fc(i,20+i,hits=13,dirty=1 if i%2==0 else 0xffffffff,drive=6)for i in range(8)]
 full += [cc(i,2+i,hits=17,dirty=1 if i%2==0 else 2,drive=7)for i in range(4)]
 for name in ['native_fs_flush_clusters','native_fs_flush_FAT','native_fs_flush_directory_sectors','native_fs_flush_cache_core','native_fs_flush_cache']:
  for failure in [None,1,2,3]:
   sequence([(name,[]),(name,[])],name+'-repeat-fail-'+str(failure),cache=full,
    status={('write',failure):-1}if failure else{})
 for second in [20,30,99]:
  one('native_fs_flush_FAT',[],'second-FAT-policy-'+str(second),cache=[fc(7,27,dirty=1)],first_fat=20,second_fat=second,fat_sectors=10)
 for partial in [0,1]:
  cache=[cc(0,4,hits=1,dirty=1),cc(1,6,hits=1,dirty=1)]
  sequence([('native_fs_write_directory_cluster',[1,2,OUT]),('native_fs_flush_clusters',[])],
   'cluster-partial-evict-then-flush-'+str(partial),cache=cache,spc=2,cluster_bytes=1024,cluster_count=32,
   status={('write',1):-1},partial={('write',1):partial})
  sequence([('native_fs_flush_FAT',[]),('native_fs_flush_FAT',[])],
   'FAT-write-status-fail-completion-'+str(partial),cache=[fc(7,27,dirty=1)],
   status={('write',1):-1},partial={('write',1):partial})
 for failure in [None,1,4,8]:
  for status in [-1,0xffff]:
   sequence([('native_fs_refresh_cache',[]),('native_fs_refresh_cache',[])],
    'refresh-short-result-'+str((failure,status)),cache=full,status={('read',failure):status}if failure else{})
 for name in ['native_fs_reset_directory_cache','native_fs_reset_cluster_cache','native_fs_reload_FAT_cache']:
  one(name,[],name+'-full-state',cache=full)
 for name in ['native_fs_flush_cache_core','native_fs_flush_cache','native_fs_refresh_cache']:
  one(name,[],name+'-unready',ready=0,cache=full)
 entry=bytearray(32);entry[:11]=b'NEWNAME TXT';entry[11]=32;struct.pack_into('<HHHI',entry,22,0x1234,0x5822,2,0xabcdef01)
 for cluster,index in [(0,0),(0,15),(2,0),(3,15)]:
  f=bytearray(80);f[4:36]=entry;struct.pack_into('<I',f,40,200);struct.pack_into('<HHH',f,44,index,cluster,index);struct.pack_into('<H',f,62,0x4000)
  for name in ['native_fs_update_file_entry','native_fs_flush_cache']:
   for fail in [None,('read',1),('write',1)]:
    actions=[(name,[FILE]if name=='native_fs_update_file_entry'else[]),('native_fs_flush_cache_core',[])]
    sequence(actions,'file-update-'+str((name,cluster,index,fail)),cluster_count=16,cache=full,
     status={fail:-1}if fail else{},writes=[(FILE,bytes(f)),(0x23088e4+396,w(FILE))])
  for heap_bytes in [0x280,0x480]:
   one('native_fs_update_file_entry',[FILE],'file-update-OOM-'+str((cluster,index,heap_bytes)),heap_bytes=heap_bytes,cluster_count=16,writes=[(FILE,bytes(f))])
 for cluster in [0,2]:
  f=bytearray(80);f[4:36]=entry;struct.pack_into('<I',f,40,200);struct.pack_into('<H',f,46,cluster);struct.pack_into('<H',f,62,0x4000)
  for partial in [0,1]:
   one('native_fs_update_file_entry',[FILE],'uncached-file-read-failure-'+str((cluster,partial)),heap_pattern=0,cluster_count=16,
    status={('read',1):-1},partial={('read',1):partial},writes=[(FILE,bytes(f))])
  one('native_fs_flush_cache',[],'flush-continues-two-OOM-file-slots-'+str(cluster),heap_bytes=0x280,cluster_count=16,
   writes=[(FILE,bytes(f)),(FILE+128,bytes(f)),(0x23088e4,w(FILE)),(0x23088e4+396,w(FILE+128))])
 return {'case_count':len(records),'function_calls':sum(counts.values()),'per_function':dict(counts),'cases':records,'stateful_sequences':sequences,
  'scope':{'all13_actual_C_subjects':set(FAMILY)<=set(counts),'full_RAM_heap_cache_filetable_CWD_errno_sem_disk_events_compared':True,
   'dirty_tags_ties_aliases_counter_wrap_error_partial_and_repeat_order':True,'only_logical_block_calls_stubbed':True,
   'real_original_copy_DMA_executes':True,'ordinary_saved_R0_R3_R15_SP_checked':True,'whole_stream38_complete_claimed':False,'NAND_physical_devices_opened':False}}

