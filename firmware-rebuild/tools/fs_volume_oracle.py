"""FS-only mount/format oracle; explicit unimplemented media management models."""
from pathlib import Path
import collections,gzip,hashlib,json,random,struct
from fs_stream_oracle_common import *
from test_c_recovery import STACK,STOP
from fs_attributes_cache_common import preserve_fixture_scratch,require_explicit_RTC
HEAP_SIZE=0x18000;GLOBALS_SIZE=0x480;SIZE=0xc000
BUFFER=BASE+0x1800;DEST=BASE+0x3000;LIST=BASE+0x800;HINT=0x2308aa8
PROBE_STATE=0x27c4000;PROBE_STATE_SIZE=384
DEVICE_INIT=0x20803f6;DEVICE_FORMAT=0x2080d3a

class VolumeGuestAdapter(CacheGuestAdapter):
 def __init__(self,guest,negative,probe):
  self.probe=probe;self.callback_diagnostics=[]
  super().__init__(guest,negative)
  try:
   for at in [DEVICE_INIT,DEVICE_FORMAT,self.probe['volume_probe_progress']]:assert self.remote.command(f'Z0,{at:x},2')=='OK'
  except Exception:
   self.remote.close();raise
 def run(self,address,args):
  r=self.remote;before=[0x13579bdf^i*0x01010101 for i in range(21)]
  before[6:10]=list(args[:4])+[0]*(4-len(args[:4]));before[15]=0;before[16]=address;before[17]=0;before[18]=STACK
  r.write(STACK,w(STOP)+words(*args[4:]));r.setregs(before);self.events=[]
  for _ in range(128):
   response=r.command('c');assert response.startswith(('T05','S05')),response
   after=r.regs();pc=after[16]
   if pc in self.negative:raise AssertionError('old recovered provider '+hex(pc))
   if pc in {BLOCK_READ,BLOCK_WRITE}:
    after[4]=self.block(after);after[16]=0x27ff020;r.write(0x27ff020,bytes.fromhex('4006'));r.setregs(after);continue
   if pc in [DEVICE_INIT,DEVICE_FORMAT]:
    function='volume_probe_init'if pc==DEVICE_INIT else'volume_probe_format'
    arguments=[]if pc==DEVICE_INIT else[hex(after[6])]
    self.events.append({'operation':'unrecovered-media-management-model','native_entry':hex(pc),'arguments':arguments,'actual_test_C_model':function,'FS_initialized_at_call':int.from_bytes(r.read(READY,4),'little'),'format_gate_at_call':int.from_bytes(r.read(0x2308be8,4),'little')})
    # Explicit lower-device model entry; normal caller return PC/SP and all
    # arguments stay intact. No FS algorithm or callback result is stubbed.
    after[16]=self.probe[function];r.setregs(after);continue
   if pc==self.probe['volume_probe_progress']:
    self.events.append({'operation':'actual-progress-callback','percent':after[6]})
    assert r.command(f'z0,{pc:x},2')=='OK';ret=int.from_bytes(r.read(after[18],4),'little');word=r.read(pc,2).hex()
    assert r.command('s').startswith(('T05','S05'));stepped=r.regs()
    self.callback_diagnostics.append({'subject':hex(address),'callback':hex(pc),'percent':after[6],
     'actual_caller_return_PC':hex(ret),'before_registers':after,'first_word':word,'after_first_instruction_registers':stepped,
     'callback_executed_without_result_or_return_substitution':True})
    assert r.command(f'Z0,{pc:x},2')=='OK';continue
   assert pc==STOP,('unexpected stop',hex(pc));break
  else:raise AssertionError('volume fixture stop budget128 exceeded')
  assert after[:4]==before[:4]and after[15]==0 and after[18]==STACK+4,'normal C33 saved-register/SP ABI'
  self.last_regs=after;return None if address in self.void_entries else after[4]

 def block(self,regs):
   op='read'if regs[16]==BLOCK_READ else'write';device,sector,count,buffer=regs[6:10]
   self.model['counters'][op]+=1;ordinal=self.model['counters'][op]
   status=self.model['status'].get((op,ordinal),0);done=count if status!=-1 else self.model['partial'].get((op,ordinal),0)
   assert count<=64,('block count outside fixture domain',count)
   if op=='read':
    data=b''.join(self.model['disk'].get(sector+i,bytes(((sector+i)*17+j*13)&255 for j in range(512)))for i in range(count))
    if done:self.remote.write(buffer,data[:512*min(done,count)])
   else:
    data=self.remote.read(buffer,count*512)
    for i in range(min(done,count)):self.model['disk'][sector+i]=data[512*i:512*(i+1)]
   self.events.append({'operation':op,'device':device,'sector':sector,'count':count,'buffer':hex(buffer),
    'status':status,'format_gate_at_block':int.from_bytes(self.remote.read(0x2308be8,4),'little'),'completed_sectors':min(done,count),'data_sha256':hashlib.sha256(data).hexdigest()})
   return status&0xffffffff

def _exercise(guests,lookup,out,probe):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);rng=random.Random(9288541)
 records=[];counts=collections.Counter();sequences=[];bootstrap_records=[];stage='volume';iteration_only=False;limit=None
 stack_buffers=[]
 def events_for_compare(g,name):
  events=[dict(e)for e in g.events]
  for event in events:
   if 'buffer'in event:
    pointer=int(event['buffer'],16)
    if STACK-2048<=pointer<STACK:
     assert event['count']==1
     stack_buffers.append({'function':name,'actual_address':hex(pointer),'canonical':'private-sector-buffer'})
     event['buffer']='private-sector-buffer'
  return events
 def sequence(actions,label,writes=(),disk=None,status=None,partial=None,heap_bytes=HEAP_SIZE,spc=1,cluster_bytes=None,
               cluster_count=32,fat_kind=1,first_fat=20,second_fat=30,fat_sectors=10,end_cluster=0xff8,cache=None,
               bootstrap=None,reserve=0,ready=1,root_sectors=2,heap_pattern=None,device_capacity=65536,device_init_result=0,device_format_result=0,emit_progress=1,callback_result=-123,callback_mutation=0):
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
    g.remote.write(READY,w(ready));g.remote.write(THRESHOLDS,struct.pack('<16H',*[0xff8 if i==1 else 0xfff8 for i in range(16)]))
    g.remote.write(0x2308bd8,w(device_capacity));g.remote.write(0x2308be8,w(1))
    g.remote.write(0x2308a7a,struct.pack('<H',2));g.remote.write(0x2308a80,w(32));g.remote.write(0x2308a94,w(32*spc))
    g.remote.write(PROBE_STATE,words(device_init_result,device_format_result,emit_progress,callback_result)+bytes(PROBE_STATE_SIZE-16));g.remote.write(PROBE_STATE+32,w(callback_mutation))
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
      'globals':g.remote.read(GLOBALS,GLOBALS_SIZE).hex(),'runtime_errno':g.remote.read(0x2268278,4).hex(),'device_model_and_actual_callbacks':g.remote.read(PROBE_STATE,PROBE_STATE_SIZE).hex(),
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
     (out/'volume-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,'prior_steps':steps,'differences':differences,'all_values':values},indent=2)+'\n')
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

 def boot(spc=1,copies=2,clusters=32,root_entries=32,reserved=1,fat_sectors=2,signature=(0xeb,0x55,0xaa)):
  raw=bytearray(512);raw[0],raw[510],raw[511]=signature
  raw[13]=spc;raw[16]=copies;struct.pack_into('<H',raw,14,reserved)
  struct.pack_into('<H',raw,17,root_entries);struct.pack_into('<H',raw,22,fat_sectors)
  total=clusters*spc+reserved+fat_sectors*copies+(root_entries>>4)
  if total<=65535:struct.pack_into('<H',raw,19,total)
  else:struct.pack_into('<I',raw,32,total)
  return bytes(raw),total
 def mounted(spc=1,**kwargs):
  raw,total=boot(spc=spc,**kwargs);old=volume(max(spc,1));disk={32:raw,33:old['disk'][20],34:bytes(512),35:old['disk'][20],36:bytes(512)}
  disk.update({37:old['disk'][40],38:old['disk'][41]})
  disk.update({39+k-42:value for k,value in old['disk'].items()if k>=42})
  return {'disk':disk,'spc':spc,'root_sectors':2,'writes':[(0x2308a94,w(total))]}

 for value in [0,65536,0xffffffff]:
  one('native_fs_device_sector_count',[],'media-capacity-'+hex(value),device_capacity=value)
 for name in ['native_fs_allocate_directory_cache','native_fs_allocate_cluster_cache','native_fs_allocate_FAT_cache']:
  for heap in [0x220,0x800,0x1000,0x2800,HEAP_SIZE]:
   one(name,[],name+'-heap-'+hex(heap),heap_bytes=heap)
 for spc in [2,32]:
  one('native_fs_allocate_cluster_cache',[],'cluster-allocation-spc-'+str(spc),spc=spc)
 for status in [-1,-65537,1]:
  one('native_fs_allocate_FAT_cache',[],'FAT-cache-short-status-'+str(status),status={('read',3):status})
 for spc in [1,2,4,32,128]:
  for copies in [0,1,2,3]:
   raw,total=boot(spc,copies)
   one('native_fs_decode_boot_sector',[PATH,0],'decode-BPB-'+str((spc,copies)),
    writes=[(PATH,raw),(0x2308a94,w(total))])
 for clusters in [0,1,4084,4085,65524,65525,65535]:
  raw,total=boot(clusters=clusters)
  one('native_fs_decode_boot_sector',[PATH,0],'decode-cluster-threshold-'+str(clusters),writes=[(PATH,raw),(0x2308a94,w(total))])
 for pointer,drive in [(0,0),(PATH,-1),(PATH,1)]:
  raw,total=boot();one('native_fs_decode_boot_sector',[pointer,drive],'decode-null-drive-'+str((pointer,drive)),writes=[(PATH,raw),(0x2308a94,w(total))])
 raw,total=boot(spc=0)
 one('native_fs_decode_boot_sector',[PATH,0],'decode-zero-SPC',writes=[(PATH,raw),(0x2308a94,w(total))])
 for pointer in [0x2308a60,0x2308a6a,0x2308a74]:
  raw,total=boot();one('native_fs_decode_boot_sector',[pointer,0],'BPB-alias-volatile-fields-'+hex(pointer),writes=[(pointer,raw),(0x2308a94,w(total))])
 for status in [0,-1,-65537,1]:
  one('native_fs_load_boot_sector',[BUFFER],'load-BPB-status-'+str(status),**amend(mounted(),status={('read',1):status}))
 for signature in [(0,0,0),(0,0x55,0),(0,0,0xaa),(0xe9,0,0),(0xeb,0,0)]:
  one('native_fs_init',[],'mount-signature-OR-'+str(signature),**mounted(signature=signature))
 for spc in [1,2,32]:
  steps=sequence([('native_fs_init',[]),('native_fs_getcwd',[OUT,520]),('native_fs_stat',[PATH,OUT+544])],
   'mount-real-root-query-'+str(spc),**amend(mounted(spc),writes=[(PATH,b'\\\0')]))
  assert steps[0]['return']==0 and steps[2]['return']==0
 for result in [-1,1,65536]:
  one('native_fs_init',[],'device-init-failure-'+str(result),**amend(mounted(),device_init_result=result))
 for heap in [0x220,0x800,0x1000,0x2000,0x2800,0x3000,0x3800]:
  one('native_fs_init',[],'mount-partial-allocation-'+hex(heap),**amend(mounted(),heap_bytes=heap))
 for failed_read in [2,3,7,10]:
  one('native_fs_init',[],'mount-read-failure-'+str(failed_read),**amend(mounted(),status={('read',failed_read):-1}))
 one('native_fs_init',[],'mount-ignores-first-status-with-defined-buffer',**amend(mounted(),status={('read',1):-1},partial={('read',1):1}))
 one('native_fs_init',[],'mount-invalid-BPB-SPC',**mounted(spc=0))
 sequence([('native_fs_init',[]),('native_fs_init',[]),('native_fs_getcwd',[OUT,520])],
  'repeat-mount-retains-native-allocation-policy',**mounted())

 callback=probe['volume_probe_progress']
 for capacity in [32768,65536,131072]:
  one('native_fs_format',[0,callback],'format-capacity-'+str(capacity),device_capacity=capacity)
 for label in [b'',b'ABC',b'123456789012345',b'\xd6\xd0\xce\xc4VOL']:
  one('native_fs_format',[PATH,callback],'format-label-'+label.hex(),writes=[(PATH,label+b'\0')])
 for label in [0,1,PATH]:
  one('native_fs_format',[label,0],'format-no-callback-'+str(label),writes=[(PATH,b'NAME\0')])
 one('native_fs_format',[1,callback],'format-special-one-disables-callback')
 for result in [-1,1,-65537]:
  one('native_fs_format',[0,callback],'device-format-status-'+str(result),device_format_result=result)
 one('native_fs_format',[0,callback],'format-no-device-progress-final100-only',emit_progress=0)
 one('native_fs_format',[0,callback],'actual-final-callback-errno-mutation-before-refresh',callback_mutation=0xdec0de)
 for ordinal in [1,2,3,14,15,45,46,47,48,49,50]:
  one('native_fs_format',[0,callback],'format-partial-write-failure-'+str(ordinal),status={('write',ordinal):-1})
 one('native_fs_format',[0,callback],'format-failed-MBR-write-completed-sector',status={('write',49):-1},partial={('write',49):1})
 for failed_read in [1,4,8]:
  one('native_fs_format',[0,callback],'format-refresh-read-failure-'+str(failed_read),status={('read',failed_read):-1})

 opened=lambda steps,guests:next(s['return']for s in reversed(steps)if s['function']=='native_fs_fopen')
 steps=sequence([('native_fs_format',[PATH,callback]),('native_fs_init',[]),('native_fs_getcwd',[OUT,520]),
  ('native_fs_stat',[PATH+64,OUT+544]),('native_fs_fopen',[PATH+128,PATH+256]),
  ('native_fs_fwrite',[DEST,1,600,opened]),('native_fs_fclose',[opened]),('native_fs_get_free',[0,OUT+576]),
  ('native_fs_fopen',[PATH+128,PATH+260]),('native_fs_fread',[DEST+1024,1,600,opened]),
  ('native_fs_fclose',[opened]),('native_fs_flush_cache_core',[])],
  'actual-format-mount-root-create-write-close-free-open-read-chain',
  writes=[(PATH,b'VOLNAME\0'),(PATH+64,b'\\\0'),(PATH+128,b'\\Fresh Long File.bin\0'),(PATH+256,b'w\0'),(PATH+260,b'r\0')])
 assert steps[0]['return']==steps[1]['return']==steps[3]['return']==0
 assert steps[5]['return']==steps[9]['return']==600
 result={'cases':records,'case_count':len(records),'function_calls':sum(counts.values()),'per_function':dict(counts),
  'stateful_sequences':sequences,'stack_sector_buffer_observations':stack_buffers,
  'actual_callback_instruction_traces':[g.callback_diagnostics for g in guests],
  'scope':{'only_FS_mount_format_and_capacity_provider_recovered':True,
   'media_init_and_low_level_format_explicit_unimplemented_C_test_models':True,
   'physical_block_read_write_only_other_results_modeled':True,
   'actual_callback_C_and_FAT_heap_cache_path_stream_provider_execution':True,
   'no_NAND_SD_DMA_device_or_physical_format_claim':True}}
 with gzip.open(out/'cases.json.gz','wt')as stream:json.dump(records,stream)
 (out/'volume-validation.json').write_text(json.dumps({k:v for k,v in result.items()if k!='cases'},indent=2)+'\n')
 return result
