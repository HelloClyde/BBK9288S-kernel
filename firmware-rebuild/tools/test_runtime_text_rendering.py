"""Font25 ordinary oracle; also count its actual existing Time paint subject.

The caller supplies three stopped guests and text_rendering_inputs containing
profile/module/breakpoints. No source is imported from build/private caches.
"""
from text_rendering_cases import NEW_FONT_FUNCTIONS,exercise as actual_cases
from text_rendering_scope import REQUIRED_C_PROVIDERS,owned_scope
FAMILY_FUNCTIONS=NEW_FONT_FUNCTIONS+('native_time_PaintTimeFields',)
REQUIRED_SUBJECT_COVERAGE=NEW_FONT_FUNCTIONS
VOID_CONTRACTS=('native_gui_text_BlitGlyph','native_gui_text_DrawGlyph','native_gui_text_StartString','native_gui_text_Measure','native_time_PaintTimeFields')
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':119,'function_calls':119}}
def exercise(guests,lookup,out):
    with owned_scope(guests,lookup,out)as(adapters,spec):result=actual_cases(adapters,lookup,out,spec)
    assert len(result['cases'])==result['function_calls']==119
    assert set(result['per_function'])<=set(FAMILY_FUNCTIONS)
    assert set(REQUIRED_SUBJECT_COVERAGE)<=result['per_function'].keys()
    assert result['result']=='PASS_NORMAL_TEXT_RAWFONT_CHARSET_PIXELS_THREE_WAY'
    result['component_result']=result['result'];result['result']='PASS'
    return result
