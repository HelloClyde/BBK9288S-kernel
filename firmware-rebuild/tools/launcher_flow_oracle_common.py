"""Caller-owned loader15 CPU view and complete cold-fixture state lease.
No Guest, transport, process or global STOP is mutated. Profile/module inputs
are explicitly supplied by the caller on each guest.launcher_flow_inputs.
"""
from pathlib import Path
from contextlib import contextmanager
from contextvars import ContextVar
from collections.abc import Mapping
import collections,gzip,hashlib,json,random,struct,subprocess
from test_c_recovery import ROOT,config,STOP as CALLER_STOP

STACK=0x26fe000;STOP=0x26ff040;RET=0x26ff020;BASE=0x26d0000;SIZE=0x4000
WIN=BASE+0x100;DC=BASE+0x500;OUT=BASE+0x800;HEAP=BASE+0x1000;PATH=BASE+0x2000;APP_LOG=BASE+0x3000
GA=0x22a4200;GN=0x300;K=0x2380600;KN=0x400
w=lambda n:struct.pack('<I',n&0xffffffff)
words=lambda *ns:b''.join(w(n)for n in ns)
sha=lambda raw:hashlib.sha256(raw).hexdigest()
ASSETS=Path(__file__).resolve().parents[1]/'tests/fixtures/launcher-flow'
APP=(ASSETS/'app.bin').read_bytes()
_SCOPE=ContextVar('launcher_flow_scope')
class ScopedSpec(Mapping):
 def __getitem__(self,key):return _SCOPE.get()['spec'][key]
 def __iter__(self):return iter(_SCOPE.get()['spec'])
 def __len__(self):return len(_SCOPE.get()['spec'])
SPEC=ScopedSpec()
REQUIRED_GUEST_QEMU_ARGS=('-rtc','base=2024-02-29T05:34:12,clock=vm','-icount','shift=0,align=off,sleep=off')
SOURCE_SHA256='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
# Source ends at2268084; this entire native writable-global interval was zero
# in the frozen stopped guests. Neither C image is allowed in this interval.
RAM_RANGES=((0x2268084,0x2396000-0x2268084),(BASE,SIZE),(0x26fb000,0x2800000-0x26fb000))
MMIO_RANGES=((0x402d8,3),)

class ReservedRemote:
 """Track only our BP ownership; known caller BP insert/delete are no-ops."""
 def __init__(self,remote,reserved):self.remote=remote;self.reserved=frozenset(reserved);self.owned=set()
 def __getattr__(self,name):return getattr(self.remote,name)
 def command(self,command):
  if command.startswith(('Z0,','z0,')):
   parts=command.split(',');assert parts[2]=='2','unexpected breakpoint width'
   pc=int(parts[1],16);adding=command.startswith('Z0,')
   if pc in self.reserved:return 'OK'
   if adding and pc in self.owned:return 'OK'
   if not adding and pc not in self.owned:return 'OK'
   result=self.remote.command(command)
   if result=='OK':self.owned.add(pc)if adding else self.owned.remove(pc)
   return result
  return self.remote.command(command)
 def close(self):
  for pc in tuple(self.owned):
   assert self.remote.command(f'z0,{pc:x},2')=='OK';self.owned.remove(pc)

class FlowGuestAdapter:
 def __init__(self,guest,table,spec,index,guards,reserved):
  self.remote=ReservedRemote(guest.remote,reserved);self.name=('factory','candidate','alternate')[index]
  self.void_entries=set(getattr(guest,'void_entries',set()))|{table[f['name']]for f in spec['functions']if f.get('return')=='void'}
  self.actual_watches={};self.actual_event_watches={};self.body_trace=[]
  try:
   for pc in guards:assert self.remote.command(f'Z0,{pc:x},2')=='OK'
  except BaseException:
   self.remote.close();raise
 def close(self):self.remote.close()
 def run(self,address,args,handlers=None):
  r=self.remote;before=[0x13579bdf^i*0x01010101 for i in range(21)]
  before[6:10]=list(args[:4])+[0]*(4-len(args[:4]));before[15]=0;before[16]=address;before[17]=0;before[18]=STACK
  r.write(STACK,words(STOP,*args[4:]));r.write(RET,bytes.fromhex('4006'));r.setregs(before);events=[];owned=set();watch=dict(getattr(self,'actual_watches',{}));observed_events=dict(getattr(self,'actual_event_watches',{}));pending={};trace=getattr(self,'body_trace',[])
  for pc,(name,kind,arity)in observed_events.items():
   assert pc not in watch;watch[pc]=name
  try:
   assert not set(watch)&set(handlers or{}),'actual body observation must not also be a result fixture'
   for pc in set(handlers or{})|set(watch):assert r.command(f'Z0,{pc:x},2')=='OK';owned.add(pc)
   while True:
    response=r.command('c');assert response.startswith(('T05','S05')),response
    after=r.regs();pc=after[16]
    if pc in pending:
     for record in pending.pop(pc):
      assert after[18]==record['entry_SP']+4
      record['return_R4']=after[4];record['return_SP']=after[18];record['real_return_observed']=True
      if record.get('actual_connection_event'):
       record['connection_MMIO_after']=[r.read(a,1).hex()for a in(0x40277,0x40287)]
      if record.get('actual_heap_query'):
       record['heap_controls_after']=r.read(0x231a790,20).hex();record['heap_statistics_after']=r.read(0x22f8510,8).hex()
       assert record['heap_controls_after']==record['heap_controls_before'],'heap query changed allocator controls'
      if record['name']=='native_gui_GetMessage':record['message_after']=r.read(record['arguments'][0],28).hex()
      trace.append(record)
     if pc!=STOP and pc not in watch and pc not in(handlers or{}):
      assert r.command(f'z0,{pc:x},2')=='OK';owned.discard(pc);continue
    if pc==STOP:break
    if pc in watch:
     sp=after[18];return_pc=struct.unpack('<I',r.read(sp,4))[0]
     record={'name':watch[pc],'entry':hex(pc),'entry_SP':sp,'return_PC':hex(return_pc),'arguments':list(after[6:10]),'first_instruction_raw':r.read(pc,2).hex()}
     if pc in observed_events:
      observed_name,kind,arity=observed_events[pc];assert arity<=4
      events.append({'kind':kind,'args':list(after[6:6+arity])})
      if kind=='connection_MMIO_action':record['actual_connection_event']=True;record['connection_MMIO_before']=[r.read(a,1).hex()for a in(0x40277,0x40287)]
      elif kind=='heap_free_bytes':record['actual_heap_query']=True;record['ABI_argument_count']=0;record['heap_controls_before']=r.read(0x231a790,20).hex()
     pending.setdefault(return_pc,[]).append(record)
     if return_pc!=STOP and return_pc not in owned:assert r.command(f'Z0,{return_pc:x},2')=='OK';owned.add(return_pc)
     assert r.command(f'z0,{pc:x},2')=='OK';response=r.command('s');assert response.startswith(('T05','S05'));record['first_instruction_step_PC_after']=hex(r.regs()[16]);assert r.regs()[16]!=pc
     assert r.command(f'Z0,{pc:x},2')=='OK';continue
    assert pc in(handlers or{}),('unexpected PC / old native-body guard',hex(pc),self.name)
    value,event=handlers[pc](r,after);events.append(event);after[4]=value&0xffffffff;after[16]=RET;r.setregs(after)
   assert not pending,'unfinished actual body calls'
   self.body_trace=trace
   assert after[:4]==before[:4]and after[15]==0 and after[18]==STACK+4,'callee-save/SP'
   return None if address in self.void_entries else after[4],events
  finally:
   for pc in owned:assert r.command(f'z0,{pc:x},2')=='OK'

def zero_inputs(g):
 r=g.remote
 for at,n in [(BASE,SIZE),(GA,GN),(K,KN),(STACK-0x3000,0x4000)]:r.write(at,bytes(n))
 r.write(0x22931e8,bytes(4));r.write(0x23806d4,words(160,240));r.write(PATH,b'A:\\demo.exe\0');r.write(WIN,w(0x110001))

def same(results,out,label,extra=None):
 if not results[0]==results[1]==results[2]:
  failure={'label':label,'results':results,**(extra or{})};(out/'first-difference.json').write_text(json.dumps(failure,indent=2)+'\n');raise AssertionError(label)
 return sha(json.dumps(results[0],sort_keys=True).encode())

def compiled_app(out):
 out=Path(out)/'compiled-app';out.mkdir(parents=True,exist_ok=True)
 obj=out/'app.o';elf=out/'app.elf';binary=out/'app.bin'
 commands=[[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-c',str(ASSETS/'app.c'),'-o',str(obj)],
  [str(config.TOOLCHAIN/'ld.lld.exe'),'-T',str(ASSETS/'app.ld'),str(obj),'-o',str(elf)],
  [str(config.TOOLCHAIN/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)]]
 for command in commands:subprocess.run(command,check=True,capture_output=True)
 assert binary.read_bytes()==APP,'fresh compiled C app differs from frozen56B fixture'
 report={'commands':commands,'source_SHA256':sha((ASSETS/'app.c').read_bytes()),'payload_SHA256':sha(APP),'payload_bytes':len(APP),'actual_entry':'0x2700000','no_external_SDK_headers':True,
  'tool_SHA256':{Path(c[0]).name:sha(Path(c[0]).read_bytes())for c in commands}}
 (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n');return report

def original_records(phase,records):
 with gzip.open(ASSETS/'native-records.json.gz','rt',encoding='utf-8')as f:expected=json.load(f)[phase]
 assert records==expected,'frozen record/order/digest differs: '+phase

def caller_inputs(guests,lookup):
 assert len(guests)==len(lookup)==3
 assert sha(config.SOURCE.read_bytes())==SOURCE_SHA256
 inputs=[]
 for guest in guests:
  data=getattr(guest,'launcher_flow_inputs',None)
  if not isinstance(data,dict)or not {'profile','module','breakpoints'}<=data.keys():
   raise ValueError('caller must supply launcher_flow_inputs profile,module,complete reserved breakpoints')
  spec=data['profile']
  if not isinstance(spec,dict):spec=json.loads(Path(spec).read_text())
  assert spec['source_sha256']==SOURCE_SHA256
  inputs.append({**data,'profile':spec,'breakpoints':frozenset(data['breakpoints'])})
 assert all(d['profile']==inputs[0]['profile']for d in inputs),'different profile contracts between guests'
 spec=inputs[0]['profile'];functions=spec['functions']
 for namespace in ['imports','bindings']:
  for name,value in spec.get(namespace,{}).items():
   try:address=int(value,16)
   except (ValueError,TypeError):continue
   assert not any(int(f['start'],16)<=address<int(f['end'],16)for f in functions),'numeric boundary bypasses recovered C: '+name
 for f in functions:
  assert lookup[0][f['name']]==int(f['start'],16),'factory entry differs: '+f['name']
 assert inputs[0]['module']is None,'factory must not use a C module'
 bounds=[]
 for i in [1,2]:
  meta=inputs[i]['module'];assert isinstance(meta,dict)
  at=int(meta['address'],16);end=at+meta['bytes'];assert 0x2396000<=at<end<=0x2400000
  assert not(at<0x2800000 and end>0x2700000),'code overlaps full application RAM'
  assert not any(at<a+n and end>a for a,n in RAM_RANGES),'module overlaps fixture lease'
  for f in functions:
   name=f['name'];actual=int(meta['symbols'][name],16)
   assert lookup[i][name]==actual and at<=actual<end,'actual module lookup/bounds differ: '+name
  actual=guests[i].remote.read(at,meta['bytes']);assert sha(actual)==meta['sha256'],'actual guest module bytes differ'
  bounds.append((at,end))
 from oracle_module_ownership import validate_live_module_pair
 validate_live_module_pair(guests[1:],[data['module']for data in inputs[1:]],lookup[1:])
 for guest in guests:
  args=getattr(getattr(guest,'process',None),'args',None)
  if args is not None:
   for flag,value in zip(REQUIRED_GUEST_QEMU_ARGS[::2],REQUIRED_GUEST_QEMU_ARGS[1::2]):
    assert flag in args and args[args.index(flag)+1]==value,'caller must pin RTC/icount'
 return inputs,spec

@contextmanager
def fixture_adapters(guests,lookup,out):
 """Snapshot before writes; restore complete RAM/MMIO/21regs/BP on all exits."""
 inputs,spec=caller_inputs(guests,lookup);token=_SCOPE.set({'spec':spec});leases=[];adapters=[];report={'result':'INCOMPLETE_AFTER_EXCEPTION','RAM_ranges':[(hex(a),n)for a,n in RAM_RANGES],'MMIO_ranges':[(hex(a),n)for a,n in MMIO_RANGES],'guests':[]}
 try:
  for guest,data in zip(guests,inputs):
   r=guest.remote;lease={'guest':guest,'RAM':[(a,r.read(a,n))for a,n in RAM_RANGES],'MMIO':[(a,r.read(a,n))for a,n in MMIO_RANGES],'regs':r.regs(),'namespace':dict(vars(guest)),'void_values':set(getattr(guest,'void_entries',set())),'inputs':data};leases.append(lease)
  for i,(guest,data)in enumerate(zip(guests,inputs)):
   for at,n in RAM_RANGES:guest.remote.write(at,bytes(n))
   guards={old for name,old in lookup[0].items()if i and name in lookup[i]and lookup[i][name]!=old and 0x2396000<=lookup[i][name]<0x2400000}
   adapter=FlowGuestAdapter(guest,lookup[i],spec,i,guards,data['breakpoints']);adapters.append(adapter)
   assert adapter.remote.command(f'Z0,{STOP:x},2')=='OK'
  yield adapters
  report['result']='PASS'
 finally:
  cleanup_errors=[]
  for adapter in reversed(adapters):
   try:adapter.close()
   except Exception as e:cleanup_errors.append(repr(e))
  for lease in reversed(leases):
   guest=lease['guest'];r=guest.remote
   try:
    for at,raw in lease['RAM']+lease['MMIO']:r.write(at,raw)
    for at,raw in lease['RAM']+lease['MMIO']:assert r.read(at,len(raw))==raw,('state lease not restored',hex(at))
    r.setregs(lease['regs']);assert r.regs()==lease['regs'],'caller21regs not restored'
    assert set(vars(guest))==set(lease['namespace'])and all(vars(guest)[n]is v for n,v in lease['namespace'].items()),'caller guest namespace changed'
    assert set(getattr(guest,'void_entries',set()))==lease['void_values'],'caller void contracts changed'
    report['guests'].append({'all_saved_RAM_and_MMIO_restored_byte_exact':True,'all21_registers_restored':True,'guest_namespace_identity_unchanged':True,'caller_reserved_breakpoints_preserved':[hex(a)for a in sorted(lease['inputs']['breakpoints'])],'caller_module':None if lease['inputs']['module']is None else lease['inputs']['module']['sha256']})
   except Exception as e:cleanup_errors.append(repr(e))
  _SCOPE.reset(token);report['scope_ContextVar_restored']=True;report['cleanup_errors']=cleanup_errors
  Path(out).mkdir(parents=True,exist_ok=True);(Path(out)/'state-lease-validation.json').write_text(json.dumps(report,indent=2)+'\n')
  if cleanup_errors:raise AssertionError('loader fixture cleanup failed: '+repr(cleanup_errors))

# Actual no-argument heap query replaces the old misidentified trace(label).
# The old policy's UI/FS receivers keep their explicit historical scope.
def prepare_policy_actual_heap(g,n):
 base=0x2750000;size=0x10000;g.remote.write(base,bytes([0x69])*size)
 # Explicit normal uncontended semaphore input, matching the existing real-FS
 # fixture; actual twai_sem/sig_sem still execute, never return stubs.
 sem=0x2319ef4;g.remote.write(sem,words(sem,sem)+bytes([1,1,0xa5,0x5a]));g.remote.write(0x2319e00,bytes(2))
 value,events=g.run(n['native_heap_init'],[base+0x100,base+size-0x100]);assert value==0 and events==[]
 allocations=[]
 for amount in(32,96,64):
  pointer,events=g.run(n['native_runtime_malloc'],[amount]);assert not events and base<=pointer<base+size and not pointer&3;allocations.append(pointer)
 _,events=g.run(n['native_runtime_free'],[allocations[1]]);assert not events
 return {'actual_SDK_heap_init_range':[base+0x100,base+size-0x100],'actual_allocations':allocations,'sizes':[32,96,64],'actual_free':allocations[1],'nonempty_live_and_free_blocks':True}

def begin_actual_heap_queries(g,n):
 assert not g.actual_event_watches
 watches=dict(g.actual_watches);assert n['native_heap_GetFreeBytes']not in watches and n['native_heap_UpdateFreeStatistics']not in watches
 watches[n['native_heap_UpdateFreeStatistics']]='native_heap_UpdateFreeStatistics';g.actual_watches=watches
 g.actual_event_watches={n['native_heap_GetFreeBytes']:('native_heap_GetFreeBytes','heap_free_bytes',0)}
 return len(g.body_trace)

def finish_actual_heap_queries(g,start):
 g.actual_event_watches={};g.actual_watches={}
 trace=g.body_trace[start:];queries=[r for r in trace if r.get('actual_heap_query')];updates=[r for r in trace if r['name']=='native_heap_UpdateFreeStatistics']
 assert queries and len(queries)==len(updates)and all(r.get('real_return_observed')for r in queries+updates)
 assert all(r['ABI_argument_count']==0 and r['heap_controls_before']==r['heap_controls_after']for r in queries)
 semantic=[{'return_R4':r['return_R4'],'heap_controls':r['heap_controls_after'],'heap_statistics':r['heap_statistics_after']}for r in queries]
 return semantic,trace

def migrated_heap_records(phase,records,out):
 assert phase in('old-Home4','real-Home-FS')
 with gzip.open(ASSETS/'native-records.json.gz','rt',encoding='utf8')as f:old=json.load(f)[phase]
 assert[(r['function'],r['label'])for r in records]==[(r['function'],r['label'])for r in old]
 assert len(records)==(4 if phase=='old-Home4' else 2)
 # New digests come from actual factory/linked/moved strict comparisons;
 # no old digest, label argument or ordinary return is copied into results.
 proof={'scope':'live stock reference migration for actual noarg heap query with valid real heap inputs','old_reference_sha256':sha((ASSETS/'native-records.json.gz').read_bytes()),'old_reference_records_retained':old,'actual_new_three_way_records':records,'old_digest_equality_claimed':False,'all_case_labels_order_and_coverage_retained':True,'old_JSON_backfilled_into_results':False,'selected_heap_provider_return_fixture':False}
 (Path(out)/(phase+'-actual-heap-migration.json')).write_text(json.dumps(proof,indent=2)+'\n');return proof
