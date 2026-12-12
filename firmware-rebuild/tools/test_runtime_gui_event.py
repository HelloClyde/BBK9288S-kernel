"""Event28 full normal input acquisition and message-ring algorithms in C."""
from gui_event_scope import DATASET,FUNCTIONS,REQUIRED_C_PROVIDERS,owned_scope
from gui_event_cases import exercise as cases
from gui_event_natural import exercise as natural_cases
from gui_event_matrix import exercise as matrix_cases,scenes as matrix_scenes
FAMILY_FUNCTIONS=FUNCTIONS+('native_gui_GetMessage',)
REQUIRED_SUBJECT_COVERAGE=FUNCTIONS
VOID_CONTRACTS=tuple(row['name']for row in DATASET['functions']if row['return']=='void')
REQUIRED_FRESH_HARDWARE_GUESTS=True
DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True
GUEST_INPUT_CONTEXT='gui_event_inputs'
EXTRA_EXERCISES=('exercise_matrix','exercise_natural')
EXPECTED_COUNTS={'exercise':{'cases':28,'function_calls':28},'exercise_matrix':{'cases':39,'function_calls':39},'exercise_natural':{'cases':1,'function_calls':1}}
assert len(matrix_scenes(None))==39

def exercise(guests,lookup,out):
    with owned_scope(guests,lookup,out)as(g,spec,contexts):return cases(g,lookup,out,spec)

def exercise_natural(guests,lookup,out):
    with owned_scope(guests,lookup,out)as(g,spec,contexts):return natural_cases(g,lookup,out,spec)

def exercise_matrix(guests,lookup,out):
    with owned_scope(guests,lookup,out)as(g,spec,contexts):return matrix_cases(g,lookup,out,spec)
