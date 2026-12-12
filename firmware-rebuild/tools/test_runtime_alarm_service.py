"""Alarm10 normal family; caller owns and loads dedicated hardware guests."""
from contextlib import contextmanager
from pathlib import Path
import json
from test_c_recovery import STACK
from alarm_service_oracle_common import RtcGuest,DATA,SIZE,FLAGS,SDK_BASE,hardware_snapshot,REQUIRED_GUEST_QEMU_ARGS
import alarm_service_fs_fixture as FS
from alarm_cases_pure import exercise as pure_cases
from alarm_cases_files import exercise as file_cases
from alarm_cases_sdk import exercise as sdk_cases
from alarm_actual_gui_commit import exercise as natural_cases
from alarm_sdk_probe import build_probe
from alarm_time_gui_cases import F,HEAP,HEAP_SIZE,FRAMEBUFFER,FRAMEBUFFER_SIZE
DATASET=json.loads((Path(__file__).parent/'fixtures/alarm-service-family.json').read_text())
FAMILY_FUNCTIONS=tuple(n for n,r in DATASET['functions'])
VOID_CONTRACTS=tuple(n for n,r in DATASET['functions']if r=='void')
SOURCE_GROUP=tuple(DATASET['sources']);REQUIRED_C_PROVIDERS=tuple(DATASET['required_C_providers'])
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
# The readonly RTC second remains12 until the final file exercise deliberately
# programs its normal end-of-year clock input. These guests are then disposed.
EXTRA_EXERCISES=('exercise_sdk','exercise_natural','exercise_files')
EXPECTED_COUNTS={'exercise':{'cases':155,'function_calls':155},'exercise_sdk':{'cases':2,'function_calls':2},'exercise_natural':{'cases':1,'function_calls':1},'exercise_files':{'cases':51,'function_calls':51}}
REQUIRED_FRESH_HARDWARE_GUESTS=True
DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True
GUEST_INPUT_CONTEXT='alarm_service_inputs'
SCRATCH=((DATA,SIZE),(SDK_BASE,0x100),(FLAGS,16),(0x3fc0,8),(FS.BASE,0xc000),(FS.HEAP,FS.HEAP_SIZE),
 (FS.GLOBALS,FS.GLOBALS_SIZE),(0x2308840,4),(0x2391878,16),(FS.READY,10),(0x2319a00,0xb00),(FS.HEAP_GLOBALS,20),(0x2268278,4),
 (F.BASE,F.SIZE),(F.G,F.GS),(F.K,F.KS),(HEAP,HEAP_SIZE),(FRAMEBUFFER,FRAMEBUFFER_SIZE),(0x27c0000,256),
 (0x2306ff8,40),(0x3fdd,1),(0,256),(0x22f8554,28),(STACK-0x4000,0x4100),(0x27ed000,0x1020),(0x27ff020,2),(0x20009ac,4))

def contracts(lookup):
 rows=[*DATASET['functions'],*DATASET['time_function_contracts'],*DATASET['known_void_contracts']]
 return {'functions':[{'name':n,'return':r}for n,r in rows if n in lookup]}

@contextmanager
def lease(guests,lookup,out,*,fresh):
 assert len(guests)==len(lookup)==3
 for n in (*FAMILY_FUNCTIONS,*REQUIRED_C_PROVIDERS):assert all(n in r for r in lookup),n
 for g in guests:
  assert all(a in g.process.args for a in REQUIRED_GUEST_QEMU_ARGS)
  if fresh:assert g.remote.read(0x40154,1)==b'\x0c','dedicated fresh RTC input required before normal alarm family'
 saved=[[(at,g.remote.read(at,n))for at,n in SCRATCH]for g in guests];voids=[set(getattr(g,'void_entries',set()))for g in guests]
 try:yield
 finally:
  for g,regions in zip(guests,saved):
   for at,data in reversed(regions):g.remote.write(at,data)
   for at,data in regions:assert g.remote.read(at,len(data))==data
  assert all(set(getattr(g,'void_entries',set()))==v for g,v in zip(guests,voids))
  receipt={'result':'PASS','RAM_ROM_stack_caller_code_restored':True,'raw_void_contracts_unchanged':True,'hardware_snapshots':[hardware_snapshot(g)for g in guests],
   'hardware_seconds_not_claimed_snapshot_restored':True,'dedicated_guest_disposal_required_after_family':True}
  (Path(out)/'lease-validation.json').write_text(json.dumps(receipt,indent=2)+'\n')

@contextmanager
def adapters(guests,lookup,out,*,fresh):
 with lease(guests,lookup,out,fresh=fresh):
  active=[]
  try:
   for i,g in enumerate(guests):active.append(RtcGuest(g,lookup[i],lookup[0],i,contracts(lookup[i])))
   yield active
  finally:
   for g in active:g.close();assert not g.remote.active

def finish(result,expected):
 result['function_calls']=sum(result['per_function'].values());assert result['case_count']==len(result['cases'])==result['function_calls']==expected
 return result

def exercise(guests,lookup,out):
 with adapters(guests,lookup,out,fresh=True)as g:result=pure_cases(g,lookup,out)
 return finish(result,155)

def exercise_sdk(guests,lookup,out):
 meta,code=build_probe(out)
 with adapters(guests,lookup,out,fresh=True)as g:result=sdk_cases(g,lookup,out,meta,code)
 return finish(result,2)

def exercise_natural(guests,lookup,out):
 with lease(guests,lookup,out,fresh=True):result=natural_cases(guests,lookup,out)
 result['scope']+='; actual per-VM Data1 and caller-owned module contexts; legacy renderer fixtures preserved as separate historical component evidence'
 return finish(result,1)

def exercise_files(guests,lookup,out):
 with adapters(guests,lookup,out,fresh=True)as g:result=file_cases(g,lookup,out)
 return finish(result,51)
