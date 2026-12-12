"""Font25 v2 cached-DC regression; original119 remains a separate exercise."""
from text_cache_dc_cases import exercise as actual_cases,CACHE_CLOSURE
from text_rendering_scope import REQUIRED_C_PROVIDERS as FONT_DEPENDENCIES
FAMILY_FUNCTIONS=('native_gui_TextOutLen',)
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
REQUIRED_C_PROVIDERS=tuple(dict.fromkeys((*FONT_DEPENDENCIES,*CACHE_CLOSURE)))
VOID_CONTRACTS=()
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':24,'function_calls':24}}

def exercise(guests,lookup,out):
    result=actual_cases(guests,lookup,out)
    assert result['case_count']==result['function_calls']==len(result['cases'])==24
    assert set(result['per_function'])==set(FAMILY_FUNCTIONS)
    result['manually_constructed_valid_Window_ClipState_BlockHeap_objects']=True
    result['CreateWindowEx_or_outer_event_loop_execution_claimed']=False
    return result
