"""Portable ordinary DrawTextEx closure and an actual button layout consumer."""
from draw_text_cases import NEW_DRAW_FUNCTIONS,exercise as actual_cases
from draw_text_scope import owned_scope,REQUIRED_C_PROVIDERS
FAMILY_FUNCTIONS=NEW_DRAW_FUNCTIONS+('native_gui_button_CalcTextRect','native_gui_static_proc')
REQUIRED_SUBJECT_COVERAGE=NEW_DRAW_FUNCTIONS
VOID_CONTRACTS=('native_gui_text_RenderLine','native_gui_button_CalcTextRect')
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':421,'function_calls':421}}

def exercise(guests,lookup,out):
    with owned_scope(guests,lookup,out)as(adapters,spec):result=actual_cases(adapters,lookup,out,spec)
    assert len(result['cases'])==result['function_calls']==421
    assert set(result['per_function'])<=set(FAMILY_FUNCTIONS)
    assert set(REQUIRED_SUBJECT_COVERAGE)<=result['per_function'].keys()
    return result
