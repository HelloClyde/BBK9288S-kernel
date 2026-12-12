"""GUI58 actual startup/shutdown; fresh disposed MMIO guests, explicit gaps.

No result handlers. Default successful class dirty-tail differences are separate
nonordinary observations, not erased. Fonts/heap/ROS/console/GC/regions execute C;
event acquisition at20374A8 and five uncalled control WndProcs remain typed native.
"""
from gui_lifecycle_scope import DATASET,FUNCTIONS,REQUIRED_C_PROVIDERS,owned_scope
from gui_lifecycle_cases import exercise_support,exercise_complete as complete_cases
from gui_lifecycle_natural import exercise as natural_cases
from gui_lifecycle_mmio_trace import exercise as mmio_cases
from gui_lifecycle_compatibility import exercise as compatibility_cases
FAMILY_FUNCTIONS=FUNCTIONS+tuple(DATASET['consumer_subjects'])
REQUIRED_SUBJECT_COVERAGE=FUNCTIONS
VOID_CONTRACTS=tuple(f['name']for f in DATASET['functions']if f['return']=='void')
EXTRA_EXERCISES=('exercise_complete','exercise_natural','exercise_mmio','exercise_compatibility')
EXPECTED_COUNTS={'exercise':{'cases':102,'function_calls':102},'exercise_complete':{'cases':7,'function_calls':7},'exercise_natural':{'cases':8,'function_calls':8},'exercise_mmio':{'cases':1,'function_calls':1},'exercise_compatibility':{'cases':0,'function_calls':0,'intentional_differences':2}}
REQUIRED_FRESH_HARDWARE_GUESTS=True
DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True
GUEST_INPUT_CONTEXT='gui_lifecycle_inputs'
def exercise(guests,lookup,out):
 with owned_scope(guests,lookup,out)as(g,spec,contexts):return exercise_support(g,lookup,out,spec)
def exercise_complete(guests,lookup,out):
 with owned_scope(guests,lookup,out)as(g,spec,contexts):return complete_cases(g,lookup,out,spec)
def exercise_natural(guests,lookup,out):
 with owned_scope(guests,lookup,out)as(g,spec,contexts):return natural_cases(g,lookup,out,spec)
def exercise_mmio(guests,lookup,out):
 with owned_scope(guests,lookup,out)as(g,spec,contexts):return mmio_cases(g,lookup,out,spec,[c['module']for c in contexts])
def exercise_compatibility(guests,lookup,out):
 with owned_scope(guests,lookup,out)as(g,spec,contexts):return compatibility_cases(g,lookup,out,spec)
