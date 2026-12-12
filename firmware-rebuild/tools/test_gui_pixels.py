"""Complete pixel20 portable frontdoor: 3703 strict records,26 separate edges.

The caller owns original/linked/moved guests, loading and transport. All
pixel/color/geometry/mapping bodies execute. Only the original typed callback
pointer slots are normalized. No result stub or callee PC transfer is used.
Reserve RAM2740000..2746000,2292500..2293600,226809C,23806D4 and oracle STACK.
This component owns its old-entry guards and positive/return trace breakpoints.
"""
from pathlib import Path
from test_c_recovery import ROOT
from test_system_c import OracleGuest
import gui_pixel_raster_oracle as raster
import gui_pixel_shadow_oracle as shadow
import gui_pixel_gdi_oracle as gdi

RASTER_FUNCTIONS=tuple(raster.ORIGINAL)
GDI_FUNCTIONS=tuple('native_gui_'+row[0]for row in gdi.ROWS)
FAMILY_FUNCTIONS=RASTER_FUNCTIONS+GDI_FUNCTIONS
VOID_CONTRACTS=tuple(sorted({'native_gui_'+n for n in raster.VOID}|{'native_gui_'+n for n,a,b,ret,source in gdi.ROWS if ret=='void'}))
EXTRA_EXERCISES=('exercise_shadow_alias','exercise_gdi_pixels')
EXPECTED_COUNTS={'exercise':{'cases':1361,'function_calls':1361},'exercise_shadow_alias':{'cases':3,'function_calls':3},'exercise_gdi_pixels':{'cases':2339,'function_calls':2339,'input_domain_observations':26}}
SOURCE_GROUP=('gui_raster_pixel.c','gui_gal_color.c','gui_gdi_pixel.c')
GDI_SUPPORT=('native_gui_IntersectRect','native_gui_PtInRect','native_gui_internal_RefreshDCClip','native_runtime_map_divide')

class ReservedRemote:
 def __init__(self,remote):self.remote=remote;self.active=set()
 def __getattr__(self,name):return getattr(self.remote,name)
 def command(self,text):
  result=self.remote.command(text)
  if result=='OK'and text.startswith(('Z0,','z0,')):
   at=int(text.split(',')[1],16)
   if text.startswith('Z0,'):self.active.add(at)
   else:self.active.discard(at)
  return result
 def close(self):
  for at in tuple(self.active):assert self.remote.command(f'z0,{at:x},2')=='OK';self.active.remove(at)

class PixelGuestAdapter(OracleGuest):
 """Local receiver only; the caller guest/class/void set are never changed."""
 def __init__(self,guest,negative,void_entries):
  self.remote=ReservedRemote(guest.remote);self.void_entries=set(getattr(guest,'void_entries',set()))|set(void_entries)
  try:
   for at in negative:assert self.remote.command(f'Z0,{at:x},2')=='OK'
  except Exception:self.remote.close();raise
 def close(self):self.remote.close()

def positive_lookup(lookup,kind):
 """Exclude legacy aliases and unrelated full-kernel symbols from trace_real."""
 wanted=RASTER_FUNCTIONS if kind in ['raster','shadow']else FAMILY_FUNCTIONS+GDI_SUPPORT
 result=[]
 for table in lookup:
  assert set(wanted)<=table.keys(), 'all actual pixel/geometry providers required'
  selected={n:table[n]for n in wanted}
  assert len(set(selected.values()))==len(selected), 'positive provider names must be unique real entries'
  result.append(selected)
 return result

def _shadow_metadata(result):
 for record in result['cases']:
  record['function']='native_gui_fb2_DrawPixel'

def _run(guests,lookup,out,kind):
 assert len(guests)==len(lookup)==3
 out=Path(out);out.mkdir(parents=True,exist_ok=True);selected=positive_lookup(lookup,kind);adapters=[]
 try:
  for i,g in enumerate(guests):
   negative={old for n,old in lookup[0].items()if i and n in lookup[i]and lookup[i][n]!=old and lookup[i][n]>=0x2396000}
   if i:
    assert {lookup[0][n]for n in FAMILY_FUNCTIONS}<=negative, 'complete C pixel20 closure required'
   adapters.append(PixelGuestAdapter(g,negative,{table[n]for table in [lookup[i]]for n in VOID_CONTRACTS}))
  if kind=='raster':result=raster.exercise(adapters,selected,out);expected=EXPECTED_COUNTS['exercise']
  elif kind=='shadow':result=shadow.exercise(adapters,selected,out);_shadow_metadata(result);expected=EXPECTED_COUNTS['exercise_shadow_alias']
  else:
   result=gdi.exercise(adapters,selected,selected[0],out);expected=EXPECTED_COUNTS['exercise_gdi_pixels']
   observations=result['input_domain_corrections']
   assert len(observations)==26 and sum(bool(x['different'])for x in observations)==20
   result['input_domain_observation_count']=26
   result['input_domain_differences']=20;result['input_domain_coincidences']=6
   result['observed_invocations_including_input_domain_edges']=len(result['cases'])+26
  result['per_function']=result.pop('counts');result['case_count']=len(result['cases']);result['function_calls']=sum(result['per_function'].values())
  assert result['case_count']==expected['cases']and result['function_calls']==expected['function_calls']
  result['scope']={'caller_owns_guests_loading_transport':True,'all_real_C_pixel_geometry_and_mapping_bodies_execute':True,
   'no_pixel_result_stubs_or_callee_PC_transfer':True,'old_provider_negative_guards_preserved_for_all_current_C_entries':True,
   'positive_trace_lookup_only_real_named_providers':list(selected[0]),'only_existing_verified_callback_slot_normalization':True,
   'whole_RAM_globals_defined_returns_and_trace_compared':True,'ordinary_R0_R3_R15_SP_checked':True,
   '26_input_domain_observations_excluded_from_strict_case_and_function_counts':kind=='gdi',
   'input_domain_6_coincidences_also_excluded':kind=='gdi','physical_MMIO_NAND_GUI_or_whole_system_acceptance_claimed':False}
  return result
 finally:
  for adapter in adapters:adapter.close()

def exercise(guests,lookup,out):return _run(guests,lookup,out,'raster')
def exercise_shadow_alias(guests,lookup,out):return _run(guests,lookup,out,'shadow')
def exercise_gdi_pixels(guests,lookup,out):return _run(guests,lookup,out,'gdi')
