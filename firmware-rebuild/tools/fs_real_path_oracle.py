"""Real path/stat/FAT/cache state chains; only physical block results modeled."""
from pathlib import Path
import collections,gzip,hashlib,json,random,struct
from fs_stream_oracle_common import *
from fs_attributes_cache_common import preserve_fixture_scratch,require_explicit_RTC
SIZE=0xc000;BUFFER=BASE+0x1800;DEST=BASE+0x3000;HINT=0x2308aa8
REQUIRED_REAL_PROVIDERS=('native_fs_stat','native_fs_stat_core','native_fs_stat_file',
 'native_fs_chdir','native_fs_chdir_core','native_fs_path_select_directory',
 'native_fs_find_directory','native_fs_match_component','native_fs_next_cluster',
 'native_fs_read_directory_cluster','native_fs_read_directory_sector')

class RealStatTraceRemote:
 """Observe first real stat entry, remove BP, execute first instruction/body."""
 def __init__(self,remote,target):self.remote=remote;self.target=target;self.active=False;self.trace=[]
 def __getattr__(self,name):return getattr(self.remote,name)
 def install(self):
  assert self.remote.command(f'Z0,{self.target:x},2')=='OK';self.active=True
 def command(self,command):
  response=self.remote.command(command)
  if command=='c'and response.startswith(('T05','S05'))and self.active:
   before=self.remote.regs()
   if before[16]==self.target:
    word=self.remote.read(self.target,2).hex()
    assert self.remote.command(f'z0,{self.target:x},2')=='OK';self.active=False
    stepped=self.remote.command('s');assert stepped.startswith(('T05','S05'))
    after=self.remote.regs()
    self.trace.append({'actual_entry':hex(before[16]),'arguments':list(map(hex,before[6:8])),
     'first_instruction_word':word,'actual_first_instruction_single_step_PC':hex(after[16]),
     'SP_before':hex(before[18]),'SP_after_first_instruction':hex(after[18]),
     'no_injected_result_or_return_PC':True})
    return self.remote.command('c')
  return response
 def close(self):
  if self.active:assert self.remote.command(f'z0,{self.target:x},2')=='OK';self.active=False

class RealStatGuestProxy:
 def __init__(self,guest,target):
  self.remote=RealStatTraceRemote(guest.remote,target);self.void_entries=set(getattr(guest,'void_entries',set()))
  self.process=guest.process

def _exercise(guests,lookup,out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);rng=random.Random(9288693)
 records=[];counts=collections.Counter();sequences=[];bootstrap_records=[];stage='real-path';iteration_only=False;limit=None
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
     (out/'real-path-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,'prior_steps':steps,'differences':differences,'all_values':values},indent=2)+'\n')
     raise AssertionError(name+' '+label+' '+str(differences[:2]))
    if name in ['native_fs_fopen','native_fs_fopen_core']and len(actions)>1:assert values[0]['return']!=0,('natural open precondition failed',label)
    counts[name]+=1;records.append({'function':name,'label':label,'ordinal':len(steps),'args':args,'return':values[0]['return'],'events':values[0]['events'],'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
    arena=bytes.fromhex(values[0]['arena'])
    records[-1]['observed_cwd_strings_hex']=[arena[at-BASE:at-BASE+522].split(b'\0')[0].hex()for at in CWD]
    records[-1]['observed_current_drive']=int.from_bytes(bytes.fromhex(values[0]['current_drive']),'little')
    if name=='native_fs_stat':
     raw=arena[args[1]-BASE:args[1]-BASE+24]
     records[-1]['actual_stat_record_hex']=raw.hex();records[-1]['actual_stat_mode']=int.from_bytes(raw[2:4],'little')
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

 def paths(values):return[(PATH+64*i,text+b'\0')for i,text in enumerate(values)]
 # First stat is entered naturally from chdir; no stat result handler exists.
 v=volume();texts=[b'\\DIR',b'CHILD.TXT',b'\\DIR\\TAIL.TXT',b'..\\',b'\\EMPTY',b'\\FIRST.TXT',b'\\MISSING']
 steps=sequence([('native_fs_chdir',[PATH]),('native_fs_getcwd',[OUT,520]),
  ('native_fs_stat',[PATH+64,OUT+544]),('native_fs_stat',[PATH+128,OUT+576]),
  ('native_fs_chdir',[PATH+192]),('native_fs_getcwd2',[OUT+608,522]),
  ('native_fs_chdir',[PATH+256]),('native_fs_getcwd',[OUT+1152,520]),
  ('native_fs_chdir',[PATH+320]),('native_fs_getcwd',[OUT+1696,520]),
  ('native_fs_stat',[PATH+384,OUT+2240]),('native_fs_getdcwd',[1,OUT+2272,520])],
  'real-stat-natural-relative-cross-cluster-and-failure',**amend(v,writes=paths(texts)))
 assert [steps[i]['return']for i in [0,2,3,4,6,8,10]]==[0,0,0,0,0,0xffffffff,0xffffffff]
 assert [records[i]['observed_cwd_strings_hex'][0]for i in [1,5,7,9,11]]==[b'\\DIR'.hex(),b'\\'.hex(),b'\\EMPTY'.hex(),b'\\EMPTY'.hex(),b'\\EMPTY'.hex()]
 assert all(not records[i]['actual_stat_mode']&0x4000 for i in [2,3])
 texts=[b'B:\\DIR',b'CHILD.TXT',b'..\\',b'B:\\EMPTY']
 start=len(records)
 steps=sequence([('native_fs_chdir',[PATH]),('native_fs_getcwd2',[OUT,522]),
  ('native_fs_stat',[PATH+64,OUT+544]),('native_fs_chdir',[PATH+128]),
  ('native_fs_getcwd2',[OUT+576,522]),('native_fs_chdir',[PATH+192]),
  ('native_fs_getcwd',[CWD[1],520]),('native_fs_getdcwd',[2,OUT+1120,520])],
  'real-stat-drive-switch-and-cwd-output-alias',**amend(volume(),writes=paths(texts)))
 assert [steps[i]['return']for i in [0,2,3,5]]==[0,0,0,0]
 assert records[start+1]['observed_current_drive']==1
 assert records[start+1]['observed_cwd_strings_hex'][1]==b'\\DIR'.hex()
 assert records[start+7]['observed_cwd_strings_hex'][1]==b'\\EMPTY'.hex()
 # GBK short directory and FAT-linked tail are decoded by actual name providers.
 v=volume();root=v['disk'][40]
 root=root[:160]+entry(b'\xd6\xd0\xce\xc4       ',16,7,0)+bytes(512-192)
 texts=[b'\\\xd6\xd0\xce\xc4',b'..\\',b'\\DIR\\TAIL.TXT',b'\\DIR']
 start=len(records)
 steps=sequence([('native_fs_chdir',[PATH]),('native_fs_getcwd',[OUT,520]),
  ('native_fs_stat',[PATH,OUT+544]),('native_fs_chdir',[PATH+64]),
  ('native_fs_getcwd2',[OUT+576,522]),('native_fs_stat',[PATH+128,OUT+1120]),
  ('native_fs_chdir',[PATH+192]),('native_fs_getcwd',[OUT+1152,520])],
  'real-stat-GBK-directory-and-tail',**amend(v,disk={40:root},writes=paths(texts)))
 assert [steps[i]['return']for i in [0,2,3,5,6]]==[0,0,0,0,0]
 assert records[start+1]['observed_cwd_strings_hex'][0]==b'\\\xd6\xd0\xce\xc4'.hex()
 assert records[start+2]['actual_stat_mode']&0x4000
 texts=[b'\\DIR',b'\\DIR\\TAIL.TXT']
 steps=sequence([('native_fs_path_select_directory',[0,PATH]),('native_fs_chdir',[PATH]),
  ('native_fs_getcwd',[CWD[0],520]),('native_fs_stat',[PATH+64,PATH+64])],
  'real-stat-select-directory-and-output-alias',**amend(volume(),writes=paths(texts)))
 assert [steps[i]['return']for i in [0,1,3]]==[0,0,0]
 assert len(records)==sum(counts.values())==32
 return {'cases':records,'case_count':32,'function_calls':32,'per_function':dict(counts),
  'stateful_sequences':sequences,'scope':{'real_stat_FAT_directory_heap_cache_and_paths_execute':True,
   'only_physical_block_interface_is_fixture':True,'no_stat_result_errno_or_drive_injection':True,
   'strict_RAM_heap_globals_sem_disk_events_and_returns':True,'GBK_cross_cluster_and_aliases':True}}


def exercise(guests,lookup,out):
 require_explicit_RTC(guests)
 for index in [1,2]:
  assert all(name in lookup[index]and name in lookup[0]and lookup[index][name]!=lookup[0][name]
   for name in REQUIRED_REAL_PROVIDERS),'real path/stat closure requires actual C providers'
 proxies=[RealStatGuestProxy(g,lookup[i]['native_fs_stat'])for i,g in enumerate(guests)]
 try:
  for proxy in proxies:proxy.remote.install()
  with preserve_fixture_scratch(guests):
   with fixture_adapters(proxies,lookup,out)as adapters:
    for index in [1,2]:
     assert {lookup[0][n]for n in REQUIRED_REAL_PROVIDERS}<=adapters[index].negative
    result=_exercise(adapters,lookup,out)
  traces=[proxy.remote.trace for proxy in proxies]
  assert all(len(events)==1 and events[0]['no_injected_result_or_return_PC']for events in traces)
  assert any(event['sector']==43 for row in result['cases']for event in row['events']),'real linked directory tail was not read'
  result['scope'].update({'first_real_stat_entry_actual_instruction_step':traces,
   'old_stat_path_and_all_recovered_entry_negative_guards':True,
   'BP_RTC_RET_void_scopes_unwound':True,'caller_owns_guests_loading_transport':True})
  Path(out).mkdir(parents=True,exist_ok=True)
  (Path(out)/'real-stat-path-chain-validation.json').write_text(json.dumps({k:v for k,v in result.items()if k!='cases'},indent=2)+'\n')
  return result
 finally:
  for proxy in proxies:proxy.remote.close()

