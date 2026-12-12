"""ScrollWindow and complete native scrollbar state APIs with real ListBox consumer."""
from contextlib import ExitStack
import collections,gzip,json
from gui_scroll_services_scope import owned_scope
from scroll_provider_trace import ProviderRemote,ProviderGuest
import gui_scroll_services_direct_oracle as direct
import gui_scroll_services_consumer_oracle as consumer
FAMILY_FUNCTIONS=direct.FAMILY_FUNCTIONS
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
VOID_CONTRACTS=('native_gui_ScrollWindow',)
EXPECTED_COUNTS={'exercise':{'cases':1093,'function_calls':1093},'exercise_consumer':{'cases':384,'function_calls':384}}
EXTRA_EXERCISES=('exercise_consumer',)
def _run(module,guests,lookup,out,trace=False):
 with owned_scope(guests,lookup,FAMILY_FUNCTIONS)as local:
  if not trace:result=module.exercise(local,lookup,out)
  else:
   observers=[]
   try:
    for i,g in enumerate(local):observers.append(ProviderRemote(g.remote,{lookup[i][name]:name for name in FAMILY_FUNCTIONS}))
    result=module.exercise([ProviderGuest(g,t)for g,t in zip(local,observers)],lookup,out)
    sequences=[[x['provider']for x in t.rows]for t in observers];assert sequences[0]==sequences[1]==sequences[2]
    result['actual_provider_entries_per_guest']=dict(collections.Counter(sequences[0]));result['provider_sequence_equal']=True
    with gzip.open(out/'actual-provider-entry-traces.json.gz','wt')as stream:json.dump([t.rows for t in observers],stream)
   finally:
    for t in reversed(observers):t.close()
 records=result['cases'];counts=collections.Counter(x['function']for x in records);assert dict(counts)==result['per_function']
 for row in records:assert row.get('function')and row.get('label')and row.get('digest')
 result.update(result='PASS',case_count=len(records),function_calls=sum(counts.values()))
 result['scope']={'family':'ScrollWindow+scrollbar10','caller_owned_guests':True,'all_declared_RAM_21regs_BP_namespace_restored':True,
  'real_ListBox_geometry_thumb_FP_desktop_scroll':trace,'service_body_results_stubbed':False,'physical_display_or_NAND_claimed':False,
  'font_GAL_raster_caret_ends_typed_where_configured':True,'all10_dynamically_called_by_ListBox_claimed':False}
 return result
def exercise(guests,lookup,out):return _run(direct,guests,lookup,out)
def exercise_consumer(guests,lookup,out):return _run(consumer,guests,lookup,out,True)
