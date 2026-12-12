"""Actual logical-font lifecycle; caller owns three stopped guests."""
from font_lifecycle_cases import FONT_FUNCTIONS,exercise as actual_cases,exercise_builtin_variants as actual_variants
from font_lifecycle_scope import REQUIRED_C_PROVIDERS,owned_scope
FAMILY_FUNCTIONS=FONT_FUNCTIONS+('native_gui_TextOutLen','native_gui_SelectFont','native_gui_GetSystemFont')
REQUIRED_SUBJECT_COVERAGE=FONT_FUNCTIONS
VOID_CONTRACTS=('native_gui_DestroyLogFont',)
EXTRA_EXERCISES=('exercise_builtin_variants',)
EXPECTED_COUNTS={'exercise':{'cases':101,'function_calls':101},'exercise_builtin_variants':{'cases':6,'function_calls':6}}
def exercise(guests,lookup,out):
    with owned_scope(guests,lookup,out)as(adapters,spec):result=actual_cases(adapters,lookup,out,spec)
    assert len(result['cases'])==result['function_calls']==101
    assert set(result['per_function'])<=set(FAMILY_FUNCTIONS)
    assert set(REQUIRED_SUBJECT_COVERAGE)<=result['per_function'].keys()
    assert result['result']=='PASS_NORMAL_FONT_LIFECYCLE_THREE_WAY'
    result['component_result']=result['result'];result['result']='PASS'
    return result

def exercise_builtin_variants(guests,lookup,out):
    with owned_scope(guests,lookup,out)as(adapters,spec):result=actual_variants(adapters,lookup,out,spec)
    assert len(result['cases'])==result['function_calls']==6
    assert result['result']=='PASS_SIX_VALID_SDK_FONT_VARIANTS_THREE_WAY'
    result['component_result']=result['result'];result['result']='PASS'
    return result
