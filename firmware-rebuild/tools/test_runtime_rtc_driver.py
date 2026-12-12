"""Complete RTC15; dedicated caller-owned original/linked/moved hardware guests.

Resetting RTC seconds is irreversible through its readonly seconds lane. These
three guests must be fresh and disposed after this family. RAM/ROM/code/stack,
void contracts, negative/positive breakpoints and access watches are leased.
"""
from contextlib import contextmanager
from pathlib import Path
import collections,json
from test_c_recovery import STACK
from rtc_driver_oracle_common import RtcGuest,DATA,SIZE,FLAGS,PORTS,SDK_BASE,REQUIRED_GUEST_QEMU_ARGS,hardware_snapshot
from rtc_driver_cases_fresh import exercise as fresh_cases
from rtc_driver_cases_core import exercise as core_cases
from rtc_driver_cases_sdk import exercise as sdk_cases
from rtc_driver_cases_chains import exercise as chain_cases
from rtc_sdk_probe import build_probe
DATASET=json.loads((Path(__file__).parent/'fixtures/rtc-driver-family.json').read_text())
FAMILY_FUNCTIONS=tuple(n for n,r in DATASET['functions'])
VOID_CONTRACTS=tuple(n for n,r in DATASET['functions']if r=='void')
SOURCE_GROUP=tuple(DATASET['sources']);REQUIRED_C_PROVIDERS=tuple(DATASET['required_C_providers'])
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':666,'function_calls':666}}
REQUIRED_FRESH_HARDWARE_GUESTS=True
DISPOSE_HARDWARE_GUESTS_AFTER_EXERCISE=True
SCRATCH=((DATA,SIZE),(FLAGS,16),(SDK_BASE,0x100),(STACK-0x4000,0x4100),(0x27ff020,2),
         (0x200089c,4),(0x20008a0,4),(0x20008a8,4),(0x20008ac,4))

@contextmanager
def adapters_for(guests,lookup,out):
 assert len(guests)==len(lookup)==3
 for name in (*FAMILY_FUNCTIONS,*REQUIRED_C_PROVIDERS):assert all(name in row for row in lookup),name
 for g in guests:
  assert all(a in g.process.args for a in REQUIRED_GUEST_QEMU_ARGS)
  assert g.remote.read(0x40154,1)==b'\x0c','fresh dedicated RTC guests required; readonly seconds cannot be restored after reset'
 voids=[set(getattr(g,'void_entries',set()))for g in guests];saved=[[(at,g.remote.read(at,n))for at,n in SCRATCH]for g in guests];adapters=[];before=[hardware_snapshot(g)for g in guests]
 spec={'functions':[{'name':n,'return':r}for n,r in DATASET['functions']]+[{'name':n,'return':r}for n,r in DATASET['consumer_contracts']]}
 try:
  for i,g in enumerate(guests):
   adapter=RtcGuest(g,lookup[i],lookup[0],i,spec);adapter.sdk_input_ledger=[];adapters.append(adapter)
  yield adapters
 finally:
  for g in adapters:g.close();assert not g.remote.active
  for g,regions in zip(guests,saved):
   for at,data in reversed(regions):g.remote.write(at,data)
   for at,data in regions:assert g.remote.read(at,len(data))==data
   g.remote.write(0x40151,b'\0');g.remote.write(0x40152,b'\x03');g.remote.write(0x40153,b'\xff');g.remote.write(0x40287,b'\x02')
  assert all(set(getattr(g,'void_entries',set()))==v for g,v in zip(guests,voids))
  receipt={'RAM_ROM_code_stack_restored':True,'all_owned_breakpoints_and_watches_removed':True,
   'raw_void_sets_unchanged':True,'hardware_before':before,'hardware_after_quiesce':[hardware_snapshot(g)for g in guests],
   'hardware_not_snapshot_reversible_seconds_lane_readonly':True,'dedicated_guests_must_be_disposed':True}
  (Path(out)/'lease-validation.json').write_text(json.dumps(receipt,indent=2)+'\n')

def exercise(guests,lookup,out):
 out=Path(out);out.mkdir(exist_ok=True);results={}
 probe,code=build_probe(out)
 with adapters_for(guests,lookup,out)as adapters:
  for name,call in [('fresh',lambda p:fresh_cases(adapters,lookup,p)),('core',lambda p:core_cases(adapters,lookup,p)),
                    ('SDK',lambda p:sdk_cases(adapters,lookup,p,probe,code)),('chains',lambda p:chain_cases(adapters,lookup,p))]:results[name]=call(out/name)
  (out/'SDK-ROM-input-validation.json').write_text(json.dumps([g.sdk_input_ledger for g in adapters],indent=2)+'\n')
 counts=collections.Counter();cases=[]
 for name,result in results.items():counts.update(result['per_function']);cases.extend(dict(row,exercise=name)for row in result['cases'])
 assert len(cases)==sum(counts.values())==666
 assert set(FAMILY_FUNCTIONS)<=counts.keys()
 return {'result':'PASS','case_count':len(cases),'function_calls':sum(counts.values()),'cases':cases,'per_function':dict(counts),
  'scope':{'fresh':5,'core':603,'SDK':44,'chains':14,'new_RTC15_subject_calls':656,'existing_C_consumer_subject_calls':10,
   'dedicated_real_MMIO_guests':True,'SFR_read_or_function_result_fixtures':False,'read_write_address_width_value_order_strict':True,
   'full21_raw_diagnostics_with_ordinary_C_ABI_contract':True,'no_physical_timing_acceptance_claim':True}}
