"""Portable settings80 frontdoor; caller owns image/module loading and guests."""
from contextlib import contextmanager
from gui_actual_font_input import input_scope as actual_font_input_scope
from pathlib import Path
import collections,hashlib,json,re
from settings_gui_scenarios import FAMILY_FUNCTIONS,VOID_CONTRACTS,IGNORED_SETUP_RETURN_CONTRACTS,raw_support,raw_gui,raw_constructor,raw_modal
from settings_gui_runtime import run_actual,initialize
from fs_stream_oracle_common import actual_RTC_bridges,REQUIRED_GUEST_QEMU_ARGS
from fs_attributes_cache_common import require_explicit_RTC
from settings_native_bridges import actual_native_GDI_C_calls
REQUIRED_FRESH_HARDWARE_GUESTS=True
DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True
GUEST_INPUT_CONTEXT='system_settings_inputs'
REQUIRED_C_PROVIDERS=('native_gui_caption_pool_init','native_launcher_select_entry','native_heap_init',
                      'native_runtime_malloc','native_heap_allocate','native_ros_twai_sem','native_ros_sig_sem')
from gui_actual_font_input import REQUIRED as GUI_FONT_REQUIRED_C_PROVIDERS
REQUIRED_C_PROVIDERS=tuple(dict.fromkeys((*REQUIRED_C_PROVIDERS,*GUI_FONT_REQUIRED_C_PROVIDERS)))
EXTRA_EXERCISES=('exercise_gui','exercise_constructor','exercise_modal','exercise_setup_returns','exercise_direct_entries')
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
# GUI call totals are the explicit driver calls in each multi-message scenario.
# Internal callback/dependency calls are deliberately not added to these totals.
EXPECTED_COUNTS={'exercise':{'cases':1805,'function_calls':1805},'exercise_gui':{'cases':162,'function_calls':971},'exercise_constructor':{'cases':20,'function_calls':191},'exercise_modal':{'cases':31,'function_calls':244},'exercise_setup_returns':{'cases':2,'function_calls':2}}
EXPECTED_COUNTS['exercise_direct_entries']={'cases':22,'function_calls':22}
# The same162 message scenarios now use a real application parent and full
# normal cleanup. Count only explicit product calls; SDK fixture setup/cleanup
# and implicit callbacks are excluded. The obsolete971-call fixture count is
# kept as migration provenance, never manufactured by resetting live pools.
LEGACY_GUI_DRIVER_CALLS=971
EXPECTED_COUNTS['exercise_gui']={'cases':162,'function_calls':1567}

def exercise_direct_entries(guests,lookup,out):
 from settings_direct_scenarios import exercise
 return exercise(guests,lookup,out)
def cstring(r,a):
 b=bytearray()
 while True:
  value=r.read(a+len(b),1)[0]
  if not value:return bytes(b)
  b.append(value);assert len(b)<2048
def format_backend(r,v):
 # C33 variadic ABI: R6 dest; entrySP+4 format; SP+8 first vararg.
 sp=v[18];fmt=cstring(r,int.from_bytes(r.read(sp+4,4),'little'));tokens=re.findall(rb'%(?:[-+ #0]*\d*(?:\.\d+)?[diuxXs%])',fmt);values=[];at=sp+8
 for token in tokens:
  if token==b'%%':continue
  value=int.from_bytes(r.read(at,4),'little');at+=4
  if token[-1:]==b's':value=cstring(r,value)
  elif token[-1:]in[b'd',b'i']and value&0x80000000:value-=1<<32
  values.append(value)
 data=fmt%tuple(values);r.write(v[6],data+b'\0')
 return len(data),{'backend':'sprintf','format':fmt.hex(),'arguments':[v.hex()if isinstance(v,bytes)else v for v in values],'output':data.hex(),'ABI':'format entrySP+4,varargs entrySP+8'}
def brightness(r,v):return 0,{'backend':'unrecovered-brightness-component-boundary','argument':v[6]}
class Receiver:
 def __init__(self,g,lookup,original,index):
  self.raw=g;self.remote=g.remote;self.process=g.process;self.void_entries={lookup[n]for n in VOID_CONTRACTS};self.ignored_return_entries={lookup[n]for n in IGNORED_SETUP_RETURN_CONTRACTS};self.old_guard_entries={a for n,a in original.items()if index and n in lookup and lookup[n]!=a};self.lookup=lookup;self.persistent_guards=True;self.boundary_handlers={0x20962b4:format_backend,0x2039c80:brightness}
  if 'native_gui_SetBrightness'in lookup:
   assert self.boundary_handlers.pop(0x2039c80) is brightness
  from format_provider_scope import actual_format_contract,remove_old_format_fixture
  self.formatter_contract=actual_format_contract(lookup,index);self.formatter_entries=[];self.boundary_observers={}
  if remove_old_format_fixture(self.boundary_handlers,self.formatter_contract):self.boundary_observers[self.formatter_contract['words']]=self.observe_real_formatter
 def observe_real_formatter(self,remote,registers):
  from format_provider_scope import entry_observation
  self.formatter_entries.append(entry_observation(remote,registers))
  return {'backend':'actual-formatter-entry','role':'legacy-word-adapter','result_or_PC_stub':False}
 def run(self,address,args,handlers=None,**kwargs):
  h=dict(self.boundary_handlers);h.update(handlers or{})
  return run_actual(self,address,args,h,self.boundary_observers)
@contextmanager
def receivers(guests,lookup,out,rtc=False):
 with actual_font_input_scope(guests,lookup,out):
  assert len(guests)==len(lookup)==3;adapters=[];saved=[];installed=[];completed=False
  try:
   for i,g in enumerate(guests):
    saved.append((g.remote.read(0x27ff020,2),g.remote.read(0x21e875c,4)))
    a=Receiver(g,lookup[i],lookup[0],i);adapters.append(a)
    # Reject only boundaries actually replaced by this receiver. The volume
    # provider and its software queue now run as ordinary original/C code.
    forbidden=set(a.boundary_handlers)
    if 'native_audio_DriverSetVolume'not in lookup[0]:forbidden.add(0x208ae00)
    assert not a.old_guard_entries&forbidden,'an unrestored backend is now C; remove fixture'
    for pc in a.old_guard_entries:assert a.remote.command(f'Z0,{pc:x},2')=='OK';installed.append((a.remote,pc))
   with actual_native_GDI_C_calls(adapters,lookup,out):
    if rtc:
     require_explicit_RTC(guests)
     with actual_RTC_bridges(adapters,lookup,out):yield adapters
    else:yield adapters
   completed=True
  finally:
   Path(out).mkdir(parents=True,exist_ok=True)
   (Path(out)/"actual-formatter-consumer-chain.json").write_text(json.dumps({"result":"PASS"if completed else"FAILED_SCOPE_CLEANED","formatter_contracts":[a.formatter_contract for a in adapters],"actual_entries":[a.formatter_entries for a in adapters],"dependency_observers_added_to_case_counts":False,"old_formatter_body_guards_retained":True},indent=2)+"\n",encoding="utf8")
   for remote,pc in reversed(installed):assert remote.command(f'z0,{pc:x},2')=='OK'
   for g,(ret,entry)in zip(guests,saved):g.remote.write(0x27ff020,ret);g.remote.write(0x21e875c,entry)
def account(result,entry):
 records=result['cases'];counts=collections.Counter()
 if entry=='exercise':
  counts.update(result['per_function'])
  for row in records:row['function']=row['name']
 else:
  for j,row in enumerate(records):
   counts.update(row['driver_calls']);row.setdefault('label',entry+'-'+str(j));row['function']={'exercise_gui':'native_settings_OptionsProc','exercise_constructor':'native_settings_CreateSlider','exercise_modal':'native_settings_RunOptions'}[entry]
 result.update(result='PASS',case_count=len(records),function_calls=sum(counts.values()),per_function=dict(counts),
  counting={'records':'stateful input scenarios','calls':'explicit driver calls only; repeated callbacks/dependencies not added','implicit_dependency_calls_counted':False})
 assert len(records)==EXPECTED_COUNTS[entry]['cases']
 expected=EXPECTED_COUNTS[entry]['function_calls']
 if expected is not None:assert result['function_calls']==expected,(entry,result['function_calls'],expected)
 return result
def exercise(guests,lookup,out):
 with receivers(guests,lookup,out)as a:return account(raw_support(a,lookup,Path(out)),'exercise')
def exercise_gui(guests,lookup,out):
 from settings_actual_scope import actual_gui_scope
 from test_settings_actual_gui import exercise as actual_GUI
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 with actual_gui_scope(guests,lookup,out)as(adapters,spec,modules):
  rows=actual_GUI(adapters,lookup,out,spec,modules=modules)
 result=account(dict(cases=rows,original_message_scenarios_preserved=162,legacy_fixture_driver_calls=LEGACY_GUI_DRIVER_CALLS,actual_application_and_cleanup_migration=True),'exercise_gui')
 return result
def exercise_constructor(guests,lookup,out):
 with receivers(guests,lookup,out)as a:return account(raw_constructor(a,lookup,Path(out)),'exercise_constructor')
def exercise_modal(guests,lookup,out):
 with receivers(guests,lookup,out,rtc=True)as a:return account(raw_modal(a,lookup,Path(out)),'exercise_modal')


def exercise_setup_returns(guests,lookup,out):
 """Actual unsigned caption-init 0/1, independent of ignored scenario results.

 Heap/ROS initialization calls prepare the inputs; the two counted subjects
 are caption_pool_init itself. No result suppression, trap or callback reply
 participates in those calls. The RAM heap and pool bytes are fixed here.
 """
 assert len(guests)==len(lookup)==3
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 heap=0x2730000;size=0x7000;records=[]
 for heap_bytes,expected in ((16,0),(size,1)):
  initialize(guests,lookup);results=[]
  for i,g in enumerate(guests):
   entry=lookup[i]['native_gui_caption_pool_init']
   assert entry not in getattr(g,'void_entries',()),'nonvoid caption init return suppressed'
   assert entry not in getattr(g,'ignored_return_entries',()),'precision cannot ignore setup R4'
   if i:
    for name in REQUIRED_C_PROVIDERS:
     assert lookup[i][name]!=lookup[0][name],('legacy setup provider',name,i)
   r=g.remote;r.write(heap,b'\xa5'*size);r.write(0x229339c,b'\xa5'*0x4c)
   value,events=g.run(lookup[i]['native_heap_init'],[heap,heap+heap_bytes]);assert value==0 and not events
   value,events=g.run(entry,[]);assert value==expected and not events,(heap_bytes,i,value,expected,events)
   results.append({'return':value,'heap':r.read(heap,size).hex(),'pool':r.read(0x229339c,0x4c).hex(),
                   'heap_globals':r.read(0x231a790,20).hex(),'errno':r.read(0x22932ec,4).hex(),
                   'semaphore4':r.read(0x2319ef4,12).hex(),'IRQ_depth':r.read(0x2319e00,2).hex()})
  assert results[0]==results[1]==results[2],('caption init precision',heap_bytes)
  records.append({'function':'native_gui_caption_pool_init','label':'real-heap-capacity-'+str(heap_bytes),
                  'heap_bytes':heap_bytes,'actual_R4':[r['return']for r in results],
                  'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest(),
                  'return_not_suppressed':True})
 return {'result':'PASS','cases':records,'case_count':2,'function_calls':2,
         'per_function':{'native_gui_caption_pool_init':2},'intentional_differences':[],
         'scope':'Two nonvoid init subjects; real heap/ROS setup is not counted as an additional subject. Fixed RAM heap, no NAND or firmware write.'}
