"""Standard fresh/disposed front door for the extra natural Time stock-GC case.

The caller creates, loads and owns three guests and actual module namespaces.
The frozen Stock-GC-Time-c74ce7892292 implementation and its original one-case
inputs/assertions are reused unchanged. Observed GC methods are selection
aliases; only native_time_settings counts as the one logical call.
"""
from contextlib import contextmanager
from pathlib import Path
import json
from test_c_recovery import STOP
import test_runtime_time_settings as time_runtime
from gui_actual_gc_time_input import ALLOC,CLONE,MAP,FREE,FREEGC,HEAPFREE,TRACE
from gui_actual_frame_input import ENTRIES
from test_runtime_stock_time_gc import exercise as stock_exercise

FAMILY_FUNCTIONS=('native_time_settings',ALLOC,CLONE,MAP,FREE,FREEGC)
REQUIRED_SUBJECT_COVERAGE=('native_time_settings',)
VOID_CONTRACTS=(FREE,FREEGC)
SOURCE_GROUP=time_runtime.SOURCE_GROUP
REQUIRED_C_PROVIDERS=tuple(dict.fromkeys((*time_runtime.FAMILY_FUNCTIONS,
    *time_runtime.REQUIRED_C_PROVIDERS,*FAMILY_FUNCTIONS,HEAPFREE,*TRACE,
    *(row[0]for row in ENTRIES.values()))))
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':1,'function_calls':1,'intentional_differences':0}}
REQUIRED_FRESH_HARDWARE_GUESTS=True
DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True
GUEST_INPUT_CONTEXT='time_stock_gc_inputs'
LABEL='Time_stock_GC'

def validate(guests,lookup):
    if len(guests)!=3 or len(lookup)!=3:raise ValueError('stock Time requires three caller-owned namespaces')
    from oracle_module_ownership import _require,validate_live_module_pair
    from oracle_provider_aliases import original_provider_symbols,selected_C_provider_symbols,expand_provider_aliases
    profiles=[];modules=[]
    for i,g in enumerate(guests):
        context=getattr(g,GUEST_INPUT_CONTEXT,None)
        if not isinstance(context,dict)or set(context)!={'profile','module','kernel','breakpoints','fresh_hardware_family'}:
            raise ValueError('caller must provide exact fresh time_stock_gc_inputs')
        if context['fresh_hardware_family']!=LABEL or set(context['breakpoints'])!={STOP}:
            raise ValueError('stock Time family or STOP ownership differs')
        spec=context['profile'];module=context['module'];profiles.append(spec);modules.append(module)
        if not set(REQUIRED_C_PROVIDERS)<={f['name']for f in spec['functions']}:
            raise ValueError('stock Time actual dependency closure incomplete')
        if i==0:
            if module is not None:raise ValueError('original stock Time namespace has C module metadata')
            expected=expand_provider_aliases(spec,original_provider_symbols(spec))
        else:
            if not isinstance(module,dict):raise ValueError('actual C module metadata missing')
            expected=expand_provider_aliases(spec,selected_C_provider_symbols(spec,
                {**module['symbols'],**module.get('CPU_labels',{}),**module.get('C_support',{})}))
        if lookup[i]!=expected:raise ValueError('stock Time full actual provider namespace differs')
        owner=_require(g,module,lookup[i])
        if owner.index!=i:raise ValueError('stock Time live namespace implementation order differs')
    if any(p is not profiles[0]for p in profiles):raise ValueError('stock Time profile object identity differs')
    proof=validate_live_module_pair(guests[1:],modules[1:],lookup[1:])
    return proof

@contextmanager
def component_inputs(guests,lookup,out):
    proof=validate(guests,lookup);saved=[];primary=None
    try:
        for g in guests:
            saved.append((g,dict(vars(g))))
            context=getattr(g,GUEST_INPUT_CONTEXT)
            # This front door only lends exact read-only module/profile input
            # aliases needed by the unchanged Font/packed-lifetime component.
            for name,extra in (('text_rendering_inputs',{'breakpoints':frozenset({STOP})}),('fillbox_inputs',{})):
                if hasattr(g,name):raise ValueError('refusing ambiguous existing stock Time input alias: '+name)
                setattr(g,name,{'profile':context['profile'],'module':context['module'],**extra})
        yield
    except BaseException as error:primary=repr(error);raise
    finally:
        errors=[]
        for g,namespace in reversed(saved):
            try:
                # Inner component scopes retire observers and restore their
                # declared RAM. Restore only Python fixture attributes here.
                # Actual hardware state remains owned by caller disposal.
                vars(g).clear();vars(g).update(namespace)
                assert vars(g).keys()==namespace.keys()and all(vars(g)[k]is v for k,v in namespace.items())
            except BaseException as error:errors.append(repr(error))
        folder=Path(out);folder.mkdir(parents=True,exist_ok=True)
        (folder/'stock-Time-metadata-namespace-lease.json').write_text(json.dumps({
            'result':'PASS_NAMESPACE_RESTORED'if primary is None and not errors else'FAILED_BODY_NAMESPACE_RESTORED'if not errors else'RESTORATION_FAILURE',
            'primary_error':primary,'cleanup_errors':errors,'module_ownership':proof,
            'all_original_guest_attributes_restored_by_identity':not errors,
            'guest_construction_loading_or_building_performed':False,
            'irreversible_hardware_disposal_owner':'caller DedicatedFamilyGuests Time_stock_GC'},indent=2)+'\n',encoding='utf8')
        if errors and primary is None:raise RuntimeError(errors)

def exercise(guests,lookup,out):
    with component_inputs(guests,lookup,out):result=stock_exercise(guests,lookup,out)
    assert result['case_count']==result['function_calls']==1
    assert result['per_function']=={'native_time_settings':1}
    result['stock_GC_observed_methods_are_extra_logical_calls']=False
    return result
