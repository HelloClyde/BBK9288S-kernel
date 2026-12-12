"""Caller-owned public encoded-image APIs, full C GUI/GAL and pixel reference."""
from contextlib import ExitStack
from pathlib import Path
import collections,json
from test_c_recovery import STOP
from gui_lifecycle_scope import owned_scope
from test_runtime_bitmap_expand import Entries
from oracle_module_ownership import _require,validate_live_module_pair
from gui_public_image_cases import exercise as component
FAMILY_FUNCTIONS=('native_gui_PutImageArea','native_gui_PutSubImageArea')
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
VOID_CONTRACTS=FAMILY_FUNCTIONS
REQUIRED_C_PROVIDERS=('native_runtime_initialize_data','native_gui_InitGUI','native_gui_TerminateGUI','native_gui_GetClientDC','native_gui_ReleaseDC','native_gui_SelectClipRect','native_gui_SelectClipRegion','native_gui_gal_PutImageArea','native_gui_gal_PutSubImageArea','native_gui_fb2_PutImageArea','native_gui_internal_RefreshDCClip','native_runtime_map_divide')
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':12,'function_calls':12}}
REQUIRED_FRESH_HARDWARE_GUESTS=True
DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True
GUEST_INPUT_CONTEXT='public_image_inputs'
CONTRACTS=(('native_gui_PutImageArea',0x2022c3c,0x2022e50),('native_gui_PutSubImageArea',0x2022e50,0x2023046))

def exercise(guests,lookup,out):
    if len(guests)!=3 or len(lookup)!=3:raise ValueError('public images require original/linked/moved owners')
    contexts=[getattr(g,GUEST_INPUT_CONTEXT,None)for g in guests]
    for i,(g,c)in enumerate(zip(guests,contexts)):
        if not isinstance(c,dict)or set(c)!={'profile','module','kernel','breakpoints','fresh_hardware_family'}:raise ValueError('precise public-image context required')
        if c['fresh_hardware_family']!='GUI_public_images2'or set(c['breakpoints'])!={STOP}:raise ValueError('dedicated public-image/STOP/disposal differs')
        if _require(g,c['module'],lookup[i]).index!=i:raise ValueError('public-image implementation identity differs')
    spec=contexts[0]['profile']
    if any(c['profile']is not spec for c in contexts):raise ValueError('public-image caller profile identity differs')
    functions={f['name']:f for f in spec['functions']}
    for name,start,end in CONTRACTS:
        f=functions.get(name)
        if f is None or(int(f['start'],0),int(f['end'],0),f['source'],f['return'])!=(start,end,'gui_image_area.c','void'):raise ValueError('public-image original range/ABI differs: '+name)
    validate_live_module_pair(guests[1:],[c['module']for c in contexts[1:]],lookup[1:])
    out=Path(out);out.mkdir(parents=True,exist_ok=True);saved=[];traces=[];primary=None
    try:
        for g,c in zip(guests,contexts):
            if hasattr(g,'gui_lifecycle_inputs'):raise ValueError('refusing ambiguous GUI context alias')
            saved.append((g,dict(vars(g))));g.gui_lifecycle_inputs={**c,'fresh_hardware_family':'GUI_lifecycle58'}
        with owned_scope(guests,lookup,out)as(adapters,spec,_),ExitStack()as cleanup:
            for i,g in enumerate(adapters):
                assert g.initialized_data_module is contexts[i]['module']
                names={lookup[i][name]:name for name in FAMILY_FUNCTIONS+REQUIRED_C_PROVIDERS}
                for alias,word in spec['imports'].items():
                    at=int(word,0)
                    if 0x2000e54<=at<0x2099016 and at not in names:names[at]='native-import:'+alias
                trace=Entries(g.remote,names,{lookup[0][f['name']]for f in spec['functions']}if i else set())
                g.remote=trace;traces.append(trace);cleanup.callback(trace.close)
            rows,counts=component(adapters,lookup,out,spec,traces)
            assert len(rows)==12 and counts=={'native_gui_PutImageArea':3,'native_gui_PutSubImageArea':9}
            actual=[dict(collections.Counter(e['function']for e in t.events))for t in traces]
            assert actual[1:]==actual[:1]*2
            assert all(actual[0].get(name,0)>0 for name in FAMILY_FUNCTIONS)
            (out/'actual-provider-entry-observations.json').write_text(json.dumps([t.events for t in traces])+'\n')
            (out/'actual-provider-entry-counts.json').write_text(json.dumps(actual,indent=2)+'\n')
    except BaseException as error:primary=repr(error);raise
    finally:
        errors=[]
        for g,namespace in reversed(saved):
            try:
                del g.gui_lifecycle_inputs
                assert vars(g).keys()==namespace.keys()and all(vars(g)[k]is v for k,v in namespace.items())
            except BaseException as error:errors.append(repr(error))
        (out/'caller-namespace-lease.json').write_text(json.dumps(dict(primary_error=primary,restored=not errors,errors=errors,hardware_disposal_required=True),indent=2)+'\n')
        if errors and primary is None:raise RuntimeError(errors)
    return dict(result='PASS',cases=rows,case_count=12,function_calls=12,per_function=dict(counts),intentional_differences=[],actual_provider_entry_counts=actual,independent_packed2_reference=True,only_exact4_GC_callback_identities_canonicalized_with_producer_witnesses=True,guest_construction_loading_or_kernel_output_backfill=False,physical_device=False,NAND_opened=False)
