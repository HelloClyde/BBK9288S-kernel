"""Direct entry contracts for create_entry4args and LFN writer5args."""
from pathlib import Path
import collections,gzip,hashlib,json,random,struct
from fs_stream_oracle_common import *
from fs_attributes_cache_common import preserve_fixture_scratch,require_explicit_RTC
DIRECT_SUBJECTS={'native_fs_create_entry':4,'native_fs_write_lfn_entries':5}
SIZE=0xc000;BUFFER=BASE+0x1800;DEST=BASE+0x3000;HINT=0x2308aa8

class DirectEntryTraceRemote:
 def __init__(self,remote):self.remote=remote;self.seen=set();self.active={};self.trace=[]
 def __getattr__(self,name):return getattr(self.remote,name)
 def observe_subject(self,target,name):
  if name in self.seen:return
  assert name in DIRECT_SUBJECTS and not self.active
  assert self.remote.command(f'Z0,{target:x},2')=='OK';self.active[target]=name
 def command(self,text):
  response=self.remote.command(text)
  if text=='c'and response.startswith(('T05','S05')):
   before=self.remote.regs();pc=before[16]
   if pc in self.active:
    name=self.active.pop(pc);arity=DIRECT_SUBJECTS[name];args=list(before[6:10])
    if arity>4:args+=list(struct.unpack('<I',self.remote.read(before[18]+4,4)))
    assert self.remote.command(f'z0,{pc:x},2')=='OK'
    word=self.remote.read(pc,2).hex();assert self.remote.command('s').startswith(('T05','S05'))
    after=self.remote.regs();self.seen.add(name)
    self.trace.append({'subject':name,'arity':arity,'entry':hex(pc),'actual_arguments':list(map(hex,args)),
     'actual_fifth_argument_from_caller_stack':hex(args[4])if arity==5 else None,
     'entry_first_word':word,'PC_after_actual_first_instruction':hex(after[16]),
     'SP_before':hex(before[18]),'SP_after_first_instruction':hex(after[18]),
     'no_result_register_or_return_PC_injected':True})
    return self.remote.command('c')
  return response
 def close(self):
  for at in list(self.active):assert self.remote.command(f'z0,{at:x},2')=='OK';del self.active[at]
class TraceProxy:
 def __init__(self,g):
  self.remote=DirectEntryTraceRemote(g.remote);self.void_entries=set(getattr(g,'void_entries',set()));self.process=g.process

def _exercise(guests,lookup,out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);rng=random.Random(9288694)
 records=[];counts=collections.Counter();sequences=[];bootstrap_records=[];stage='entry';iteration_only=False;limit=None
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
     if name in DIRECT_SUBJECTS:g.remote.observe_subject(lookup[i][name],name)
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
     (out/'creation-entry-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,'prior_steps':steps,'differences':differences,'all_values':values},indent=2)+'\n')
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

 def units(name):
  count=i=0
  while i<len(name):i+=2 if name[i]>128 and i+1<len(name)else 1;count+=1
  return count
 def file_record(sub=False):return handle(position=1 if sub else 0,flags=1,parent=2 if sub else 0,nth=3,last=2)
 def create_case(sub,name,attr=32,*,failure=None,cross=False):
  path=(b'\\DIR\\'if sub else b'\\')+name;disk=disk_image()
  n=(units(name)+12)//13
  if sub:
   current,offset,previous,remaining=(3,128,2,96)if cross else(2,96+n*32,2,96)
   if cross:disk[20]=fat12({2:3,3:0xfff,4:5,5:6,6:0xfff});disk[101]=bytes(512)
  else:
   disk[200]=disk[201]=bytes(512)
   current,offset,previous,remaining=(201,32,200,0)if cross else(200,n*32,200,0)
  writes=[(PATH,path+b'\0'),(FILE,file_record(sub)),(WHERE,words(current,offset,previous,remaining)),(HINT,struct.pack('<H',7))]
  kwargs={'disk':disk,'cluster_count':16,'writes':writes}
  if failure=='cursor0':writes.append((WHERE,bytes(16)))
  if failure=='drive':writes.append((PATH,b'C:\\BAD.TXT\0'))
  if failure=='nested':writes.append((PATH,b'\\DIR\\MORE\\NEW.TXT\0'))
  if failure=='outer-OOM':kwargs['heap_bytes']=0x220
  if failure in ['inner-OOM','cross-OOM']:kwargs['heap_bytes']=0x500
  actions=[('native_fs_create_entry',[FILE,PATH,WHERE,attr]),('native_fs_flush_cache_core',[])]
  if failure is None:actions.append(('native_fs_stat',[PATH,OUT]))
  before=len(records);sequence(actions,'direct-create-'+str((sub,name.hex(),attr,failure,cross)),**kwargs)
  if failure is None:assert records[before]['return']==records[before+2]['return']==0
  else:assert records[before]['return']==0xffffffff

 for sub in [False,True]:
  for name in [b'NEW.TXT',b'Long New Name.txt',b'\xd6\xd0 New.txt']:
   for attr in [32,16]:
    raw_attr=0x120 if not sub and name==b'NEW.TXT'and attr==32 else attr
    create_case(sub,name,raw_attr)
 for sub in [False,True]:create_case(sub,b'z'*209+b'.txt',cross=True)
 for sub,name,failure in [(False,b'Long New Name.txt','cursor0'),(False,b'NEW.TXT','drive'),
  (True,b'NEW.TXT','nested'),(False,b'NEW.TXT','outer-OOM'),(True,b'NEW.TXT','inner-OOM'),
  (False,b'z'*209+b'.txt','cross-OOM')]:
  create_case(sub,name,failure=failure,cross=failure=='cross-OOM')

 def writer_case(root,name,*,cross=False,three=False,failure=None):
  n=(units(name)+12)//13;disk=disk_image();kwargs={'disk':disk,'cluster_count':16}
  if root:
   if three:current,offset,previous,remaining=202,32,200,480;kwargs['root_sectors']=3
   elif cross:
    current,offset,previous,remaining=(201,0,200,480)if n==1 else(201,32,200,512-(n-1)*32)
   else:current,offset,previous,remaining=200,n*32,200,0
   disk[200]=disk[201]=disk[202]=bytes(512)
  else:
   if cross:current,offset,previous,remaining=(3,0,2,480)if n==1 else(3,32,2,512-(n-1)*32)
   else:current,offset,previous,remaining=2,96+n*32,2,96
   disk[20]=fat12({2:3,3:0xfff,4:5,5:6,6:0xfff});disk[100]=disk[101]=bytes(512)
  buffer=bytearray(512);buffer[offset:offset+32]=short(b'SHORT   TXT')
  kwargs['writes']=[(PATH,name+b'\0'),(WHERE,words(current,offset,previous,remaining)),(BUFFER,bytes(buffer))]
  if failure=='OOM':kwargs['heap_bytes']=0x220
  if failure=='read':kwargs['status']={('read',1):-1}
  if failure=='write':
   if root:kwargs['cache']=[(SC,b''.join(sector_record(0,9+i,p,i,1)for i,p in enumerate(SB)))]
   else:kwargs['cache']=[(CC,b''.join(cluster_record(0,6+i,p,i,1)for i,p in enumerate(CB)))]
   kwargs['status']={('write',2):-1}
  raw_root=0x101 if root and not cross else int(root)
  before=len(records)
  sequence([('native_fs_write_lfn_entries',[0x10001,raw_root,WHERE,BUFFER,PATH]),('native_fs_flush_cache_core',[])],
   'direct-LFN-five-args-'+str((root,name.hex(),cross,three,failure)),**kwargs)
  assert records[before]['return']==(0xffffffff if failure else 0)

 for root in [True,False]:
  for cross in [False,True]:
   for name in [b'ABCDEFGHIJKLM',b'Long Filename.txt',b'\xd6\xd0'*8+b' name.txt']:
    writer_case(root,name,cross=cross)
 writer_case(True,b'a'*230,three=True)
 for root in [True,False]:
  for failure in ['OOM','read','write']:writer_case(root,b'Long Filename.txt',cross=True,failure=failure)
 assert len(records)==sum(counts.values())==92
 assert counts['native_fs_create_entry']==20 and counts['native_fs_write_lfn_entries']==19
 return {'cases':records,'case_count':92,'function_calls':92,'per_function':dict(counts),'stateful_sequences':sequences,
  'scope':{'direct_four_and_five_argument_entries_not_dependency_counts':True,
   'root_subdir_short_LFN_GBK_cross_sector_cluster_three_buffers_OOM_and_IO_failures':True,
   'strict_RAM_heap_errno_sem_disk_events_and_returns':True,'only_physical_block_fixture':True}}


def exercise(guests,lookup,out):
 require_explicit_RTC(guests);proxies=[TraceProxy(g)for g in guests]
 try:
  with preserve_fixture_scratch(guests):
   with fixture_adapters(proxies,lookup,out)as adapters:
    for i in [1,2]:assert {lookup[0][n]for n in DIRECT_SUBJECTS}<=adapters[i].negative
    result=_exercise(adapters,lookup,out)
  traces=[p.remote.trace for p in proxies]
  assert all({e['subject']for e in events}==set(DIRECT_SUBJECTS)for events in traces)
  assert all(len(e['actual_arguments'])==e['arity']and e['no_result_register_or_return_PC_injected']for events in traces for e in events)
  assert all(e['actual_fifth_argument_from_caller_stack']==hex(PATH)for events in traces for e in events if e['arity']==5)
  result['scope'].update({'actual_first_instruction_and_argument_ABI_traces':traces,
   'old_two_entries_and_all_recovered_providers_negative_guarded':True,
   'caller_guest_remote_void_sets_and_fixture_code_scopes_preserved':True})
  Path(out).mkdir(parents=True,exist_ok=True)
  (Path(out)/'direct-entry-validation.json').write_text(json.dumps({k:v for k,v in result.items()if k!='cases'},indent=2)+'\n')
  return result
 finally:
  for p in proxies:p.remote.close()

