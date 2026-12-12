from pathlib import Path
import collections,gzip,hashlib,json,random,struct
from fs_stream_oracle_common import *
SIZE=0xc000;BUFFER=BASE+0x1800;DEST=BASE+0x3000;HINT=0x2308aa8

def exercise(guests,lookup,out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);rng=random.Random(9288523)
 records=[];counts=collections.Counter();sequences=[];bootstrap_records=[];stage='mutation';iteration_only=False;limit=None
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
     (out/'mutation-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,'prior_steps':steps,'differences':differences,'all_values':values},indent=2)+'\n')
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

 # Complete primitive policies before the public stateful chains.
 for first in [0,ord('.'),0xe5,ord('A'),1]:
  v=volume();payload=bytearray(512);payload[0]=first
  for start in [2,0xff8]:
   steps=one('native_fs_directory_chain_empty',[0x10001,start,BUFFER],'chain-empty-'+str((first,start)),
    **amend(v,disk={42:bytes(payload),43:bytes(512)}))
   assert steps[0]['return']==(1 if start>=0xff8 or first in [0,46,0xe5]else 0)
 for failure in [1,2,3]:
  one('native_fs_directory_chain_empty',[1,2,BUFFER],'empty-ignored-read-failure-'+str(failure),
   **amend(volume(),disk={42:bytes(512),43:bytes(512)},status={('read',failure):-1},heap_pattern=0))
 for index in [0,1,15,0x10000,0x1000f]:
  sequence([('native_fs_mark_directory_entry_deleted',[0x10001,2,index,BUFFER]),('native_fs_flush_cache_core',[])],
   'delete-entry-truncation-'+hex(index),**volume())
 for cluster in [2,3,6,7,13]:
  for content in ['zero','deleted','dot','live']:
   raw=bytes(512)if content=='zero'else(bytes([0xe5])+bytes(31))*16 if content=='deleted'else entry(b'.          ',16,cluster,0)+bytes(480)if content=='dot'else entry(b'LIVE    TXT',start=4)+bytes(480)
   sequence([('native_fs_prune_empty_directory_cluster',[1,cluster]),('native_fs_next_cluster',[1,2]),('native_fs_next_cluster',[1,cluster]),('native_fs_flush_cache_core',[])],
    'prune-'+str((cluster,content)),**amend(volume(),disk={42+cluster-2:raw}))
 for failure in [1,2,3]:
  one('native_fs_prune_empty_directory_cluster',[1,3],'prune-read-failure-'+str(failure),
   **amend(volume(),disk={43:bytes(512)},status={('read',failure):-1},heap_pattern=0))
 one('native_fs_prune_empty_directory_cluster',[1,3],'prune-heap-OOM',**amend(volume(),heap_bytes=0x220))
 for root in [True,False]:
  for crossing in [False,True]:
   current,previous=(41,40)if root and crossing else(40,40)if root else(3,2)if crossing else(3,3)
   offset,remaining=(32,480)if crossing else(64,0)
   where=words(current,offset,previous,remaining)
   v=amend(volume(),writes=[(WHERE,where)],disk={40:bytes(512),41:bytes(512),42:bytes(512),43:bytes(512)})
   actions=([('native_fs_read_directory_sector',[1,current,BUFFER])]if root else[])
   actions += [('native_fs_delete_lfn_entries',[1,1 if root else 0,WHERE,BUFFER]),('native_fs_flush_cache_core',[])]
   sequence(actions,'LFN-backward-delete-'+str((root,crossing)),**v)

 for name in ['native_fs_remove_core','native_fs_remove']:
  for path in [b'\\FIRST.TXT',b'first.txt',b'\\READONLY.TXT',b'\\DIR\\CHILD.TXT',b'\\DIR\\TAIL.TXT',b'\\DIR',b'\\MISSING',b'C:\\FIRST.TXT']:
   sequence([(name,[PATH]),('native_fs_stat',[PATH,OUT]),('native_fs_flush_cache_core',[])],
    name+'-'+path.hex(),**amend(volume(),writes=[(PATH,path+b'\0')]))
 for name in ['native_fs_rmdir_core','native_fs_rmdir']:
  for path in [b'\\EMPTY',b'empty',b'\\DIR',b'\\FIRST.TXT',b'\\MISSING',b'C:\\EMPTY']:
   steps=sequence([(name,[PATH]),('native_fs_stat',[PATH,OUT]),('native_fs_flush_cache_core',[])],
    name+'-'+path.hex(),**amend(volume(),writes=[(PATH,path+b'\0')]))
   expected=0 if path.lower()in [b'\\empty',b'empty']or(name=='native_fs_rmdir'and path==b'C:\\EMPTY')else 0xffffffff
   assert steps[0]['return']==expected,(name,path,steps)
 for name in ['native_fs_mkdir_core','native_fs_mkdir']:
  for path in [b'\\NEWDIR',b'newdir',b'\\DIR\\NEW',b'\\New Long Directory',b'\\\xd6\xd0\xce\xc4 DIR',b'\\FRESH...',b'\\DIR',b'\\FIRST.TXT',b'\\MISSING\\NEW',b'C:\\NEW']:
   sequence([(name,[PATH]),('native_fs_stat',[PATH,OUT]),('native_fs_flush_cache_core',[])],
    name+'-'+path.hex(),**amend(volume(),writes=[(PATH,path+b'\0')]))
 for name in ['native_fs_rename_core','native_fs_rename']:
  for old,new in [(b'\\FIRST.TXT',b'\\RENAMED.TXT'),(b'FIRST.TXT',b'new.txt'),(b'\\FIRST.TXT',b'\\DIR\\NEW.TXT'),
     (b'\\FIRST.TXT',b'\\SECOND.BIN'),(b'\\DIR',b'\\MOVED'),(b'\\DIR',b'\\EMPTY'),
     (b'\\FIRST.TXT',b'B:\\NEW.TXT'),(b'\\MISSING',b'\\NEW'),(b'\\',b'\\NEW'),(b'\\FIRST.TXT',b'\\'),
     (b'\\FIRST.TXT',b'\\New Long Filename.txt'),(b'\\FIRST.TXT',b'\\\xd6\xd0\xce\xc4 NEW.TXT')]:
   sequence([(name,[PATH,PATH+128]),('native_fs_stat',[PATH,OUT]),('native_fs_stat',[PATH+128,OUT+64]),('native_fs_flush_cache_core',[])],
    name+'-'+str((old.hex(),new.hex())),**amend(volume(),writes=[(PATH,old+b'\0'),(PATH+128,new+b'\0')]))
  for offset in [0,1]:
   one(name,[PATH,PATH+offset],name+'-overlapping-path-inputs-'+str(offset),**amend(volume(),writes=[(PATH,b'\\FIRST.TXT\0')]))

 # Real open handles, actual C failure/close/delete ordering.
 opened=lambda steps,guests:steps[0]['return']
 for remove in ['native_fs_remove_core','native_fs_remove']:
  steps=sequence([('native_fs_fopen',[PATH,PATH+128]),(remove,[PATH]),('native_fs_fclose',[opened]),(remove,[PATH]),('native_fs_stat',[PATH,OUT])],
   'live-handle-close-remove-'+remove,**amend(volume(),writes=[(PATH,b'\\FIRST.TXT\0'),(PATH+128,b'r\0')]))
  assert [steps[i]['return']for i in [1,2,3,4]]==[0xffffffff,0,0,0xffffffff]

 # Root and subdirectory LFN names genuinely span directory sector/cluster.
 for sub in [False,True]:
  for text in [b'Long File Name.txt',b'\xd6\xd0\xce\xc4 long.txt',b'z'*209+b'.txt']:
   prefix=b'\\DIR\\'if sub else b'\\'
   v=volume();changed={}
   if sub:
    changed[42]=entry(b'.          ',16,2,0)+entry(b'..         ',16,0,0)+b''.join(entry(('F%07d'%i).encode()+b'TXT',start=0,size=0)for i in range(13))+bytes(32)
    changed[43]=bytes(512)
   else:
    changed[40]=b''.join(entry(('F%07d'%i).encode()+b'TXT',start=0,size=0)for i in range(14))+bytes(64)
    # Preserve a real DIR root entry while forcing only the last root slots free.
    changed[40]=entry(b'DIR        ',16,2,0)+changed[40][32:]
   path=prefix+text
   sequence([('native_fs_fopen',[PATH,PATH+300]),('native_fs_fwrite',[DEST,1,600,opened]),('native_fs_fclose',[opened]),
    ('native_fs_stat',[PATH,OUT]),('native_fs_remove',[PATH]),('native_fs_stat',[PATH,OUT]),('native_fs_flush_cache_core',[])],
    'actual-LFN-create-write-close-remove-'+str((sub,text.hex())),**amend(v,disk=changed,writes=[(PATH,path+b'\0'),(PATH+300,b'w\0')]))
 for text in [b'Long New Directory',b'\xd6\xd0\xce\xc4 DIRECTORY']:
  sequence([('native_fs_mkdir',[PATH]),('native_fs_rename',[PATH,PATH+128]),('native_fs_rmdir',[PATH+128]),('native_fs_flush_cache_core',[])],
   'actual-LFN-directory-create-rename-delete-'+text.hex(),**amend(volume(),writes=[(PATH,b'\\'+text+b'\0'),(PATH+128,b'\\Another Long Directory\0')]))

 # Each public wrapper and its core is exercised under real heap pressure.
 for name in ['native_fs_remove_core','native_fs_remove','native_fs_mkdir_core','native_fs_mkdir','native_fs_rmdir_core','native_fs_rmdir','native_fs_rename_core','native_fs_rename']:
  for heap_bytes in [0x220,0x400,0x600,0x800,0xb00]:
   args=[PATH,PATH+128]if'rename'in name else[PATH]
   path=b'\\NEW'if'mkdir'in name else b'\\EMPTY'if'rmdir'in name else b'\\FIRST.TXT'
   one(name,args,'real-heap-pressure-'+name+'-'+hex(heap_bytes),**amend(volume(),heap_bytes=heap_bytes,writes=[(PATH,path+b'\0'),(PATH+128,b'\\NEW.TXT\0')]))
 for name,args in [('native_fs_remove',[0]),('native_fs_mkdir',[0]),('native_fs_rmdir',[0]),('native_fs_rename',[0,0])]:
  one(name,args,'unready-null-'+name,**amend(volume(),ready=0))

 # Reachable cached root/FAT/cluster states and explicit partial lower writes.
 for name in ['native_fs_remove','native_fs_rmdir','native_fs_rename','native_fs_mkdir']:
  for operation,ordinal,partial in [('read',1,0),('read',2,1),('write',1,0),('write',2,1),('write',3,0)]:
   v=volume(root_sectors=9);cache=[];writes=[]
   for i in range(8):
    sector=41+i;cache.append((SC+20*i,sector_record(0,sector,SB[i],1,1)));writes.append((SB[i],bytes(512)))
    sector=21+i;cache.append((FC+20*i,sector_record(0,sector,FB[i],1,1)));writes.append((FB[i],bytes(512)))
   for i,cluster in enumerate([4,6,5,7]):
    cache.append((CC+16*i,cluster_record(0,cluster,CB[i],1,1)));writes.append((CB[i],v['disk'][49+cluster-2]))
   path=b'\\EMPTY'if'rmdir'in name else b'\\NEW'if'mkdir'in name else b'\\FIRST.TXT'
   writes += [(PATH,path+b'\0'),(PATH+128,b'\\NEW.TXT\0')]
   args=[PATH,PATH+128]if'rename'in name else[PATH]
   sequence([(name,args),('native_fs_flush_cache_core',[])],name+'-partial-backend-'+str((operation,ordinal,partial)),
    **amend(v,writes=writes,cache=cache,status={(operation,ordinal):-1},partial={(operation,ordinal):partial},heap_pattern=0))
 # Drive selection is returned separately from the normalized text. Public
 # mutation wrappers discard it; the core then resolves the current drive.
 steps=sequence([('native_fs_path_split_drive',[PATH,OUT]),('native_fs_rmdir',[PATH]),('native_fs_stat',[PATH+64,OUT+64])],
  'explicit-ignored-drive-result',**amend(volume(),writes=[(PATH,b'C:\\EMPTY\0'),(PATH+64,b'\\EMPTY\0')]))
 assert [row['return']for row in steps]==[2,0,0xffffffff],steps
 for name in ['native_fs_rename_core','native_fs_rename']:
  steps=sequence([(name,[PATH,PATH+128]),('native_fs_stat',[PATH+128,OUT])],
   'cross-drive-public-core-difference-'+name,**amend(volume(),writes=[(PATH,b'A:\\FIRST.TXT\0'),(PATH+128,b'B:\\NEW.TXT\0')]))
  assert steps[0]['return']==(0 if name=='native_fs_rename'else 0xffffffff),steps

 # A renamed file retains its real data chain and can still be read through
 # actual C fopen/fread, without any file-result fixture.
 for name in ['native_fs_rename_core','native_fs_rename']:
  opened_after_rename=lambda steps,guests:steps[1]['return']
  steps=sequence([(name,[PATH,PATH+128]),('native_fs_fopen',[PATH+128,PATH+300]),
    ('native_fs_fread',[OUT,1,600,opened_after_rename]),('native_fs_fclose',[opened_after_rename])],
   'rename-then-real-open-read-'+name,**amend(volume(),writes=[(PATH,b'\\FIRST.TXT\0'),(PATH+128,b'\\DIR\\TRANSFER.TXT\0'),(PATH+300,b'r\0')]))
  assert steps[0]['return']==0 and steps[2]['return']==600 and steps[3]['return']==0,steps

 # Cross-parent directory rename preserves children and updates the actual
 # dot/dotdot entry bytes by the original buffer/metadata sequence.
 for source,target,cluster in [(b'\\EMPTY',b'\\DIR\\CHANGED',7),(b'\\DIR',b'\\OTHERDIR\\MOVED',2)]:
  v=volume();root=v['disk'][40]
  changed={40:root[:160]+entry(b'OTHERDIR   ',16,11,0)+bytes(320),
   51:entry(b'.          ',16,11,0)+entry(b'..         ',16,0,0)+bytes(448)}
  steps=sequence([('native_fs_rename',[PATH,PATH+128]),('native_fs_stat',[PATH,OUT]),('native_fs_stat',[PATH+128,OUT+64]),
    ('native_fs_read_directory_cluster',[0,cluster,BUFFER]),('native_fs_flush_cache_core',[])],
   'directory-cross-parent-'+str((source,target)),**amend(v,disk=changed,writes=[(PATH,source+b'\0'),(PATH+128,target+b'\0')]))
  assert [steps[i]['return']for i in [0,1,2]]==[0,0xffffffff,0],steps
  assert all(struct.unpack('<H',g.remote.read(BUFFER+26,2))[0]==cluster for g in guests)

 # Real nested lifetime: nonempty rejection, rename, delete last child, then
 # directory removal. All intermediate names and data are actual C state.
 nested_open=lambda steps,guests:steps[2]['return']
 steps=sequence([('native_fs_mkdir',[PATH]),('native_fs_stat',[PATH,OUT]),('native_fs_fopen',[PATH+64,PATH+300]),
   ('native_fs_fwrite',[DEST,1,600,nested_open]),('native_fs_fclose',[nested_open]),('native_fs_rmdir',[PATH]),
   ('native_fs_rename',[PATH+64,PATH+128]),('native_fs_stat',[PATH+64,OUT]),('native_fs_stat',[PATH+128,OUT+64]),
   ('native_fs_remove',[PATH+128]),('native_fs_rmdir',[PATH]),('native_fs_stat',[PATH,OUT]),('native_fs_flush_cache_core',[])],
  'complete-nested-mutation-lifetime',**amend(volume(),writes=[(PATH,b'\\CREATED\0'),(PATH+64,b'\\CREATED\\FIRST.TXT\0'),
   (PATH+128,b'\\CREATED\\SECOND.TXT\0'),(PATH+300,b'w\0')]))
 assert [steps[i]['return']for i in [0,1,3,4,5,6,7,8,9,10,11]]==[0,0,600,0,0xffffffff,0,0xffffffff,0,0,0,0xffffffff],steps

 # Cross-boundary LFN deletion under genuine eviction/read failure. The
 # starting sector/cluster is loaded by real providers, not a name stub.
 for root in [True,False]:
  for operation,ordinal,completed in [('read',1,0),('read',2,1),('write',1,0),('write',2,1)]:
   v=volume(root_sectors=9);where=words(48,0,47,480)if root else words(3,0,2,480)
   cache=[];writes=[(WHERE,where)]
   for i in range(8):
    cache.append((SC+20*i,sector_record(0,40+i,SB[i],1,1)));writes.append((SB[i],v['disk'].get(40+i,bytes(512))))
   actions=([('native_fs_read_directory_sector',[1,48,BUFFER])]if root else[])
   actions += [('native_fs_delete_lfn_entries',[1,1 if root else 0,WHERE,BUFFER]),('native_fs_flush_cache_core',[])]
   sequence(actions,'LFN-delete-partial-failure-'+str((root,operation,ordinal,completed)),
    **amend(v,writes=writes,cache=cache,status={(operation,ordinal):-1},partial={(operation,ordinal):completed},heap_pattern=0))

 def volume16():
  old=volume();table=bytearray(20*512)
  for cluster,value in {0:0xfff8,1:0xffff,2:3,3:0xffff,4:5,5:0xffff,6:0xffff,7:0xffff,8:9,9:0xffff,10:0xffff,11:0xffff,12:0xffff}.items():
   struct.pack_into('<H',table,cluster*2,value)
  disk={**{20+i:bytes(table[i*512:(i+1)*512])for i in range(20)},**{40+i:bytes(table[i*512:(i+1)*512])for i in range(20)},60:old['disk'][40],61:old['disk'][41]}
  disk.update({62+c-2:old['disk'][42+c-2]for c in range(2,34)})
  return {'disk':disk,'cluster_count':5000,'fat_kind':2,'end_cluster':0xfff8,'fat_sectors':20,'second_fat':40,
   'writes':[(0x2308a8c,w(60)),(0x2308a90,w(62)),(HINT,struct.pack('<H',13))]}
 for name,path in [('native_fs_remove',b'\\FIRST.TXT'),('native_fs_remove_core',b'\\DIR\\CHILD.TXT'),
    ('native_fs_rmdir',b'\\EMPTY'),('native_fs_mkdir',b'\\NEWFAT16')]:
  sequence([(name,[PATH]),('native_fs_stat',[PATH,OUT]),('native_fs_flush_cache_core',[])],
   'FAT16-real-mutation-'+name,**amend(volume16(),writes=[(PATH,path+b'\0')]))
 sequence([('native_fs_rename',[PATH,PATH+128]),('native_fs_stat',[PATH+128,OUT]),('native_fs_remove',[PATH+128]),('native_fs_flush_cache_core',[])],
  'FAT16-rename-transfer-delete',**amend(volume16(),writes=[(PATH,b'\\FIRST.TXT\0'),(PATH+128,b'\\DIR\\RENAMED.TXT\0')]))
 sequence([('native_fs_mkdir',[PATH]),('native_fs_rename',[PATH,PATH+128]),('native_fs_rmdir',[PATH+128]),('native_fs_flush_cache_core',[])],
  'FAT16-create-rename-directory',**amend(volume16(),writes=[(PATH,b'\\Long FAT16 Directory\0'),(PATH+128,b'\\DIR\\Another Long Directory\0')]))
 sequence([('native_fs_prune_empty_directory_cluster',[1,3]),('native_fs_next_cluster',[1,2]),('native_fs_next_cluster',[1,3]),('native_fs_flush_cache_core',[])],
  'FAT16-empty-cluster-predecessor-reconnect',**amend(volume16(),disk={63:bytes(512)}))
 sequence([('native_fs_fopen',[PATH,PATH+300]),('native_fs_fwrite',[DEST,1,600,opened]),('native_fs_fclose',[opened]),
   ('native_fs_remove',[PATH]),('native_fs_flush_cache_core',[])],
  'FAT16-real-LFN-file-write-delete',**amend(volume16(),writes=[(PATH,b'\\DIR\\Long FAT16 Filename.txt\0'),(PATH+300,b'w\0')]))
 return {'case_count':len(records),'function_calls':sum(counts.values()),'per_function':dict(counts),'cases':records,'stateful_sequences':sequences,
 'scope':{'complete_mutation12_real_C':True,'only_logical_block_return_fixtures':True,'actual_FAT_cache_heap_ROS_names_paths_streams_RTC_DMA':True,
  'coherent_FAT12_20_30_root40_data42_or49_and_FAT16_20_40_root60_data62':True,'all_RAM_heap_cache_CWD_sem_disk_events_returns_exact':True,'ordinary_R0_R3_R15_SP_checked':True,
 'full21_entry_trace_diagnostic_not_public_return_guarantee':True,'no_NAND_devices':True}}
