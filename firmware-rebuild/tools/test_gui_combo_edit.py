"""Original ComboBox5 + required single-line Edit13 complete control family."""
import collections
from gui_combo_edit_scope import owned_scope
import gui_combo_edit_viewport_oracle as viewport
import gui_combo_edit_combo_oracle as combo
import gui_combo_edit_messages_oracle as messages
import gui_combo_edit_lifecycle_oracle as lifecycle
import gui_combo_edit_registration_oracle as registration
import gui_combo_edit_safety_oracle as safety
FAMILY_FUNCTIONS=viewport.FAMILY_FUNCTIONS
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
VOID_CONTRACTS=('native_gui_edit_unregister','native_gui_edit_clear_background')
EXTRA_EXERCISES=('exercise_combo','exercise_messages','exercise_lifecycle','exercise_registration','exercise_safety')
EXPECTED_COUNTS={'exercise':{'cases':670,'function_calls':670},'exercise_combo':{'cases':642,'function_calls':642},
 'exercise_messages':{'cases':884,'function_calls':884},'exercise_lifecycle':{'cases':264,'function_calls':264},
 'exercise_registration':{'cases':10,'function_calls':10,'input_domain_corrections':6},
 'exercise_safety':{'cases':0,'function_calls':0,'input_domain_corrections':4}}
def _run(module,guests,lookup,out):
 with owned_scope(guests,lookup,FAMILY_FUNCTIONS)as local:result=module.exercise(local,lookup,out)
 records=result['cases'];counts=collections.Counter(x['function']for x in records);assert dict(counts)==result['per_function']
 for record in records:assert record.get('function')and record.get('label')and record.get('digest')
 result.update(result='PASS',case_count=len(records),function_calls=sum(counts.values()))
 result['scope']={'family':'ComboBox5+single-line-Edit13','caller_owned_guests':True,'RAM_registers_breakpoints_namespace_restored':True,
  'hardware_acceptance':False,'NAND_opened':False,'GUI_event_pump_started':False,'all_callbacks_executed_claimed':False,
  'typed_font_GDI_caret_modal_popup_boundaries':True,'native_DBCS_nonreturn_not_claimed_as_equal':True,
  'additional20_old_tail_and_oversized_caption_negative_capacity_are_separate_corrections':True}
 return result
def exercise(guests,lookup,out):return _run(viewport,guests,lookup,out)
def exercise_combo(guests,lookup,out):return _run(combo,guests,lookup,out)
def exercise_messages(guests,lookup,out):return _run(messages,guests,lookup,out)
def exercise_lifecycle(guests,lookup,out):return _run(lifecycle,guests,lookup,out)
def exercise_registration(guests,lookup,out):return _run(registration,guests,lookup,out)
def exercise_safety(guests,lookup,out):return _run(safety,guests,lookup,out)
