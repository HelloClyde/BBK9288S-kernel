from fs_stream_oracle_common import *
FAMILY=('native_fs_set_next_cluster', 'native_fs_allocate_cluster', 'native_fs_release_cluster_chain')
def exercise(guests,lookup,out,limit=None):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);rng=random.Random(9288523)
 records=[];counts=collections.Counter();sequences=[];bootstrap_records=[];stage="openwrite";iteration_only=False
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

 names=[b'A',b'ABC.TXT',b'12345678.123',b'123456789.TXT',b'abc def . t x t',b'\\ROOT.EXT',b'/ROOT.EXT',b'',b'.',b'..',b'A..B',b'A.B.C',b'A.',b'.TXT',b'LONGNAMES',b'A.ABCD',b'\x81\x40file.txt']
 for name in names:
  for fn in ['native_fs_can_pack_short_name','native_fs_component_separator']:
   if not name and fn=='native_fs_component_separator':continue
   one(fn,[PATH],fn+'-'+name.hex(),writes=[(PATH,name+b'\0')])
  for off in [0,3,0x10004]:
   one('native_fs_pack_short_entry_name',[OUT,off,PATH],'pack-'+str(off)+'-'+name.hex(),writes=[(PATH,name+b'\0')])
 for off in [0,32,0xffffffe0]:
  one('native_fs_decode_file_entry',[ENTRY+32,off,FILE],'decode-offset-'+hex(off),writes=[(ENTRY,short(b'BEFORE  TXT')),(ENTRY+32,short(b'CENTER  TXT')),(ENTRY+64,short(b'AFTER   TXT'))])

 for mode in [0,1,2,0x101]:
  for parent in [0,2,0x10002]:
   one('native_fs_initialize_cluster',[0x10001,7,parent,mode],'initialize-'+str((mode,parent)),disk=disk_image(),cluster_count=16)
 one('native_fs_initialize_cluster',[0,7,2,1],'initialize-OOM',heap_bytes=0x220,cluster_bytes=1024)
 for attr in [32,16,0x110]:
  for sub in [False,True]:
   fn='native_fs_create_subdir_short'if sub else'native_fs_create_root_short'
   args=[1,PATH,FILE,attr]+([]if sub else[BUFFER])
   for nth in [0,3,15]:
    one(fn,args,fn+'-'+str((attr,nth)),disk=disk_image(),cluster_count=16,
     writes=[(PATH,b'newfile.txt\0'),(FILE,handle(parent=2 if sub else 0,nth=nth,last=2)),(HINT,struct.pack('<H',7))])
  # Genuine lower read/write failure exits and dirty victim ordering.
  for fail in [('read',1),('write',1)]:
   one('native_fs_create_root_short',[1,PATH,FILE,attr,BUFFER],'root-short-failure-'+str((attr,fail)),
    disk=disk_image(),cluster_count=16,status={fail:-1},writes=[(PATH,b'new.txt\0'),(FILE,handle()),(HINT,struct.pack('<H',7))])
 one('native_fs_create_root_short',[1,PATH,FILE,32,BUFFER],'root-short-zero-sector',writes=[(PATH,b'new.txt\0'),(FILE,handle()[:40]+w(0)+handle()[44:])])

 for name in ['native_fs_write_file_piece','native_fs_fwrite_core','native_fs_fwrite']:
  for pos,length,last,start,count in [(0,0,0,0,1),(0,1300,0,4,0),(0,1300,0,4,1),(0,1300,0,4,511),(1,1300,0,4,512),(510,1300,0,4,6),(512,1300,0,4,512),(1300,1300,0,4,512),(512,512,4,4,10),(1300,1300,6,4,200)]:
   args=[FILE,DEST,count]if name=='native_fs_write_file_piece'else[DEST,1,count,FILE]
   one(name,args,name+'-'+str((pos,length,last,start,count)),disk=disk_image(),cluster_count=16,
    writes=[(FILE,handle(pos,length,last=last,start=start)),(DEST,bytes((i*7+29)&255 for i in range(1200))),(HINT,struct.pack('<H',7))])
  for align in range(4):
   for count in [0,1,7,16]:
    args=[FILE,BUFFER+align,count]if name=='native_fs_write_file_piece'else[BUFFER+align,1,count,FILE]
    one(name,args,name+'-buffer-alias-'+str((align,count)),disk=disk_image(),cluster_count=16,writes=[(FILE,handle(position=1))])
  for fail in [1,2,3,4]:
   args=[FILE,DEST,600]if name=='native_fs_write_file_piece'else[DEST,3,200,FILE]
   one(name,args,name+'-read-failure-'+str(fail),disk=disk_image(),cluster_count=16,status={('read',fail):-1},
    writes=[(FILE,handle()),(HINT,struct.pack('<H',7))])
 for name in ['native_fs_fwrite_core','native_fs_fwrite']:
  for size,count in [(0,100),(10,0),(3,400),(7,100)]:
   one(name,[DEST,size,count,FILE],name+'-items-'+str((size,count)),disk=disk_image(),cluster_count=16,writes=[(FILE,handle()),(HINT,struct.pack('<H',7))])
 one('native_fs_fwrite_core',[0,0,1,0],'write-null-stream')
 for name,args in [('native_fs_fopen',[0,0]),('native_fs_fclose',[0]),('native_fs_update',[0]),('native_fs_fwrite',[0,1,1,0])]:
  one(name,args,'unready-'+name,ready=0)

 # Direct full-LFN creation states, including both caller stack arguments,
 # backwards sector/cluster transitions and the native collision counter.
 lfn_names=[b'Long Filename.txt',b'12345678.123',b'\x81\x40\x81\x41\x81\x42longname.txt',b'x'*13,b'x'*26,b'z'*209+b'.txt']
 for sub in [False,True]:
  fn='native_fs_create_subdir_lfn'if sub else'native_fs_create_root_lfn'
  for name in lfn_names:
   units=len(name)-sum(1 for j in range(len(name)-1)if name[j]>128 and name[j+1]>0) # these fixtures have nonoverlapping OEM pairs
   if name.startswith(b'\x81'):units=len(name)-3
   entries=(units+12)//13
   for collision in [0,1,9,10,99,100,198,199,200]:
    for attr in [32,16]:
     base=2 if sub else 200;current=base+(entries*32//512);offset=entries*32%512
     where=words(current,offset,base,0)
     disk=disk_image();disk.update({200:bytes(512),201:bytes(512),100:bytes(512),101:bytes(512)});disk[20]=fat12({2:3,3:0xfff})
     args=[1,PATH,FILE,attr]+([WHERE]if sub else[BUFFER,WHERE])
     one(fn,args,fn+'-'+str((name.hex(),collision,attr)),disk=disk,cluster_count=16,
      writes=[(PATH,name+b'\0'),(FILE,handle(flags=collision,parent=2,last=2)),(WHERE,where),(HINT,struct.pack('<H',7))])
  for name in [b'Long Filename.txt',b'z'*209+b'.txt']:
   entries=(len(name)+12)//13
   for attr in [32,16]:
    disk=disk_image();disk[100]=bytes(512)
    args=[1,PATH,FILE,attr]+([WHERE]if sub else[BUFFER,WHERE])
    where=words(0,0,0,0)if sub else words(200,entries*32,200,0)
    one(fn,args,fn+'-actual-extension-'+str((name.hex(),attr)),disk=disk,cluster_count=16,
     writes=[(PATH,name+b'\0'),(FILE,handle(flags=1,parent=2,last=0)),(WHERE,where),(HINT,struct.pack('<H',7))])
  for failure in ['OOM','no-space','read-error','missing-root-cursor']:
   disk=disk_image();disk[100]=bytes(512)
   if failure=='no-space':disk[20]=fat12({c:0xfff for c in range(2,18)})
   where=words(0,0,0,0)if failure=='missing-root-cursor'else words(2 if sub else 200,64,2 if sub else 200,0)
   kwargs={'disk':disk,'cluster_count':16,'writes':[(PATH,b'Long Filename.txt\0'),(FILE,handle(flags=1,parent=2,last=2)),(WHERE,where),(HINT,struct.pack('<H',7))]}
   if failure=='OOM':kwargs['heap_bytes']=0x220
   if failure=='read-error':kwargs['status']={('read',1):-1}
   args=[1,PATH,FILE,16]+([WHERE]if sub else[BUFFER,WHERE])
   one(fn,args,fn+'-'+failure,**kwargs)

 opened=lambda steps,gs:steps[0]['return']
 for fn in ['native_fs_fopen_core','native_fs_fopen']:
  for mode in [b'r',b'rb',b'rt',b'r+',b'rf',b'rbf',b'rff',b'rtb+',b'r++f',b'a',b'w',b'w+',b'x',b'rXYZ']:
   actions=[(fn,[PATH,PATH+64])]
   if mode!=b'x':actions += [('native_fs_ftell',[opened]),('native_fs_fread',[OUT,1,12,opened]),('native_fs_fclose',[opened])]
   sequence(actions,fn+'-mode-'+mode.decode(),disk=disk_image(),cluster_count=16,writes=[(PATH,b'\\CHILD.TXT\0'),(PATH+64,mode+b'\0'),(HINT,struct.pack('<H',7))])
  for path,mode in [(b'',b'r'),(b'\\MISSING.TXT',b'r'),(b'\\DIR',b'r'),(b'B:\\CHILD.TXT',b'r'),(b'\\FRESH.TXT',b'w'),(b'\\Long Filename.txt',b'w'),(b'\\DIR\\FRESH.TXT',b'w')]:
   actions=[(fn,[PATH,PATH+128])]
   if mode==b'w':actions += [('native_fs_fwrite',[DEST,1,600,opened]),('native_fs_update',[opened]),('native_fs_fseek',[opened,0,0]),('native_fs_fread',[OUT,1,600,opened]),('native_fs_fclose',[opened]),('native_fs_stat',[PATH,OUT+1024]),('native_fs_findfirst',[PATH,0,FFBLK]),('native_fs_findclose',[FFBLK])]
   sequence(actions,fn+'-natural-'+path.hex(),disk=disk_image(),cluster_count=16,writes=[(PATH,path+b'\0'),(PATH+128,mode+b'\0'),(HINT,struct.pack('<H',7))])
  for heap_bytes in [0x220,0x320,0x500,0x700,0xa00]:
   one(fn,[PATH,PATH+64],fn+'-heap-pressure-'+hex(heap_bytes),disk=disk_image(),cluster_count=16,heap_bytes=heap_bytes,writes=[(PATH,b'\\CHILD.TXT\0'),(PATH+64,b'rf\0')])
  for error in [1,2,3]:
   sequence([(fn,[PATH,PATH+64]),('native_fs_fwrite',[DEST,1,600,opened]),('native_fs_fclose',[opened])],fn+'-write-close-block-failure-'+str(error),
    disk=disk_image(),cluster_count=16,status={('write',error):-1},writes=[(PATH,b'\\CHILD.TXT\0'),(PATH+64,b'r+\0'),(HINT,struct.pack('<H',7))])
 one('native_fs_fclose_core',[FILE],'close-not-in-table',writes=[(FILE,handle())])
 return {'case_count':len(records),'function_calls':sum(counts.values()),'per_function':dict(counts),'cases':records,'stateful_sequences':sequences,
  'scope':{'actual_FAT_cache_heap_ROS_integer_RTC_DMA':True,'only_logical_block_read_write_fixture':True,'no_NAND_or_hardware':True}}

