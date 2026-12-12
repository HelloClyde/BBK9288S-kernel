"""Complete eight-entry formatting closure; caller owns all three guests."""
from contextlib import contextmanager
from pathlib import Path
import json
from test_c_recovery import STACK
from format_oracle_common import FormatGuest,DATA,SIZE,REQUIRED_GUEST_QEMU_ARGS
from format_cases_normal import exercise as normal_cases
from format_cases_edges import exercise_edges as edge_cases
from format_cases_callers import exercise_callers as caller_cases
from format_cases_consumer import exercise_consumer as consumer_cases
from format_time_gui_cases import F,HEAP,HEAP_SIZE,FRAMEBUFFER,FRAMEBUFFER_SIZE
HERE=Path(__file__).resolve().parent
DATASET=json.loads((HERE/'fixtures/runtime-format-family.json').read_text())
FAMILY_FUNCTIONS=tuple(n for n,r in DATASET['functions'])
VOID_CONTRACTS=tuple(n for n,r in DATASET['functions']if r=='void')
SOURCE_GROUP=tuple(DATASET['sources'])
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
REQUIRED_ORDINARY_C_HELPERS=('native_format_sprintf_words',)
REQUIRED_C_PROVIDERS=('native_runtime_memcpy','native_runtime_strlen','native_runtime_signed_divide',
 'native_runtime_unsigned_remainder','native_runtime_map_divide','native_runtime_signed_remainder',
 'native_soft_double_sub','native_soft_double_div','native_soft_double_mul','native_soft_double_to_int',
 'native_soft_int_to_double','native_soft_double_compare_wrapper_1','native_soft_double_compare_wrapper_2',
 'native_soft_double_compare_wrapper_3','native_soft_double_compare_wrapper_4','native_time_PaintTimeFields','native_time_DrawTextCells')
EXTRA_EXERCISES=('exercise_edges','exercise_callers','exercise_consumer')
EXPECTED_COUNTS={'exercise':{'cases':1457,'function_calls':1457},'exercise_edges':{'cases':75,'function_calls':75},
 'exercise_callers':{'cases':2,'function_calls':2},'exercise_consumer':{'cases':20,'function_calls':20}}
SCRATCH=((DATA,SIZE),(0x2292284,65),(STACK-0x4000,0x4100),(0x27d0000,0x2000),
 (F.BASE,F.SIZE),(F.G,F.GS),(F.K,F.KS),(HEAP,HEAP_SIZE),(FRAMEBUFFER,FRAMEBUFFER_SIZE),
 (0x2306ff8,40),(0x3fdd,1),(0,256),(0x2380000,16),(0x22f8554,28),(0x2319a00,0xb00),
 (0x231a790,20),(0x2268278,4),(0x27ed000,0x1020),(0x27ff020,2),(0x27c0000,256))
@contextmanager
def lease(guests,lookup,*,consumer=False):
 assert len(guests)==len(lookup)==3
 for n in (*FAMILY_FUNCTIONS,*REQUIRED_C_PROVIDERS):assert all(n in r for r in lookup),('missing actual C provider',n)
 for g in guests:assert all(a in g.process.args for a in REQUIRED_GUEST_QEMU_ARGS)
 saved=[[(a,g.remote.read(a,n))for a,n in SCRATCH]for g in guests]
 voids=[set(g.void_entries)if hasattr(g,'void_entries')else None for g in guests];adapters=[]
 try:
  if consumer:yield guests,lookup
  else:
   spec={'functions':[{'name':n,'return':r}for n,r in DATASET['functions']]}
   for i,g in enumerate(guests):adapters.append(FormatGuest(g,lookup[i],lookup[0],i,spec))
   yield adapters,lookup
 finally:
  for g in reversed(adapters):g.close();assert not g.remote.active
  for g,regions,previous in zip(guests,saved,voids):
   for a,data in reversed(regions):g.remote.write(a,data)
   assert (set(g.void_entries)if hasattr(g,'void_entries')else None)==previous,'caller-owned void contract mutated'
def finish(result,name):
 result['function_calls']=sum(result['per_function'].values())
 expected=EXPECTED_COUNTS[name];assert result['case_count']==expected['cases']and result['function_calls']==expected['function_calls']
 assert len(result['cases'])==result['case_count']and all('function'in r and'label'in r for r in result['cases'])
 return result
def exercise(guests,lookup,out):
 with lease(guests,lookup)as (g,l):result=normal_cases(g,l,out)
 return finish(result,'exercise')
def exercise_edges(guests,lookup,out):
 with lease(guests,lookup)as (g,l):result=edge_cases(g,l,out)
 return finish(result,'exercise_edges')
def exercise_callers(guests,lookup,out):
 for i in [1,2]:assert 'native_format_sprintf_words'in lookup[i],'driver must expose the ordinary word-adapter ELF symbol; it is not an original entry'
 with lease(guests,lookup)as (g,l):result=caller_cases(g,l,out)
 assert len(result['ordinary_C_helper_ABI_observations'])==1
 return finish(result,'exercise_callers')
def exercise_consumer(guests,lookup,out):
 spec={'functions':[{'name':n,'return':r}for n,r in [*DATASET['functions'],*DATASET['Time_functions']]]}
 with lease(guests,lookup,consumer=True)as (g,l):result=consumer_cases(g,l,out,spec)
 return finish(result,'exercise_consumer')
