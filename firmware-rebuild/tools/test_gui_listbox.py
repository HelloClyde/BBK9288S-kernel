"""Complete original ListBox family; exact valid-domain records, explicit safety observations."""
import collections
from gui_listbox_scope import owned_scope
import gui_listbox_helpers_oracle as helpers
import gui_listbox_messages_oracle as messages
import gui_listbox_lifecycle_oracle as lifecycle
import gui_listbox_registration_oracle as registration
import gui_listbox_invalid_oracle as invalid

FAMILY_FUNCTIONS=(*helpers.FAMILY_HELPERS,'native_gui_listbox_register',
    'native_gui_listbox_unregister','native_gui_listbox_proc')
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
VOID_CONTRACTS=('native_gui_listbox_content_destroy','native_gui_listbox_content_reset',
    'native_gui_listbox_item_release','native_gui_listbox_metrics','native_gui_listbox_item_rect',
    'native_gui_listbox_invalidate_item','native_gui_listbox_paint',
    'native_gui_listbox_update_scrollbar','native_gui_listbox_change_focus')
EXTRA_EXERCISES=('exercise_messages','exercise_lifecycle',
    'exercise_registration_correction','exercise_invalid_objects')
EXPECTED_COUNTS={'exercise':{'cases':1719,'function_calls':1719},
    'exercise_messages':{'cases':2146,'function_calls':2146},
    'exercise_lifecycle':{'cases':384,'function_calls':384},
    'exercise_registration_correction':{'cases':1,'function_calls':1,'input_domain_corrections':3},
    'exercise_invalid_objects':{'cases':0,'function_calls':0,'input_domain_corrections':2}}

def _run(module,guests,lookup,out,observations=False):
    with owned_scope(guests,lookup,FAMILY_FUNCTIONS)as local:
        result=module.exercise(local,lookup,out)
    if observations:
        result['input_domain_corrections']=result.pop('cases');result['cases']=[];result['per_function']={}
    records=result['cases'];counts=collections.Counter(r['function']for r in records)
    assert dict(counts)==result['per_function']
    for record in records:assert record.get('label')and record.get('function')and record.get('digest')
    result.update(result='PASS',case_count=len(records),function_calls=sum(counts.values()),per_function=dict(counts))
    result['scope']={'family':'ListBox21','caller_owned_guests':True,'physical_device':False,'NAND_opened':False,
        'GUI_run':False,'all_callbacks_executed_claimed':False,'typed_font_raster_scroll_boundaries':True,
        'scroll_receivers_are_component_fixtures':True,
        'whole_system_recovered':False,'caller_RAM_registers_breakpoints_namespace_restored':True,
        'additional20_nonzero_old_stack_and_invalid_objects_are_separate_corrections':True}
    return result
def exercise(guests,lookup,out):return _run(helpers,guests,lookup,out)
def exercise_messages(guests,lookup,out):return _run(messages,guests,lookup,out)
def exercise_lifecycle(guests,lookup,out):return _run(lifecycle,guests,lookup,out)
def exercise_registration_correction(guests,lookup,out):return _run(registration,guests,lookup,out)
def exercise_invalid_objects(guests,lookup,out):return _run(invalid,guests,lookup,out,True)
