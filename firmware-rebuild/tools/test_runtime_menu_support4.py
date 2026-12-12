"""Caller-owned MenuSupport4; the frozen84 cases execute real providers.

Four capture/restore records contain two direct calls apiece: 84 records and
88 explicit subject calls. Nested provider observations are separate counts.
"""
from contextlib import ExitStack
from pathlib import Path
import collections,json
from test_c_recovery import STOP
from gui_lifecycle_scope import owned_scope
from test_runtime_bitmap_expand import Entries
from oracle_module_ownership import _require,validate_live_module_pair
from gui_menu_support_cases import exercise as component

FAMILY_FUNCTIONS=('native_gui_GetSysCCharWidth','native_gui_GetSysTabbedTextExtent',
 'native_gui_SaveCoveredScreenBox','native_gui_PutSavedBoxOnScreen')
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
REQUIRED_C_PROVIDERS=('native_runtime_initialize_data','native_gui_SaveScreenBox')
VOID_CONTRACTS=(FAMILY_FUNCTIONS[1],FAMILY_FUNCTIONS[3])
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':84,'function_calls':88}}
REQUIRED_FRESH_HARDWARE_GUESTS=True
DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True
GUEST_INPUT_CONTEXT='menu_support_inputs'
CONTRACTS=(
 ('native_gui_GetSysCCharWidth',0x20330c4,0x20330d2,'gui_system_tabbed_text.c','int'),
 ('native_gui_GetSysTabbedTextExtent',0x20330e0,0x203319e,'gui_system_tabbed_text.c','void'),
 ('native_gui_SaveCoveredScreenBox',0x2026f44,0x2026f8a,'gui_screen_restore.c','void*'),
 ('native_gui_PutSavedBoxOnScreen',0x2026f8a,0x2026fd6,'gui_screen_restore.c','void'))
EXTRA_RAM=(0x2740000,0x800)

def validate(guests,lookup):
    if len(guests)!=3 or len(lookup)!=3:raise ValueError('MenuSupport4 requires three actual owners')
    contexts=[getattr(g,GUEST_INPUT_CONTEXT,None)for g in guests]
    for index,(g,c)in enumerate(zip(guests,contexts)):
        if not isinstance(c,dict)or set(c)!={'profile','module','kernel','breakpoints','fresh_hardware_family'}:
            raise ValueError('precise MenuSupport4 caller metadata required')
        if c['fresh_hardware_family']!='Menu_support4'or set(c['breakpoints'])!={STOP}:
            raise ValueError('MenuSupport4 dedicated/disposed hardware and STOP differ')
        if _require(g,c['module'],lookup[index]).index!=index:raise ValueError('MenuSupport4 owner order differs')
        if c['module']:
            m=c['module'];base=int(m['address'],0);end=base+m['bytes'];a,n=EXTRA_RAM
            if base<a+n and a<end:raise ValueError('MenuSupport4 test RAM overlaps actual module')
    spec=contexts[0]['profile']
    if any(c['profile']is not spec for c in contexts):raise ValueError('MenuSupport4 profile identity differs')
    functions={f['name']:f for f in spec['functions']}
    for name,start,end,source,result in CONTRACTS:
        f=functions.get(name)
        if f is None or(int(f['start'],0),int(f['end'],0),f['source'],f['return'])!=(start,end,source,result):
            raise ValueError('MenuSupport4 exact original range and ABI differ: '+name)
    for name in REQUIRED_C_PROVIDERS:
        if name not in functions:raise ValueError('MenuSupport4 missing genuine C prerequisite: '+name)
    data=functions['native_runtime_initialize_data']
    if (int(data['start'],0),int(data['end'],0),data['source'],data['return'])!=(0x2004772,0x2004794,'runtime_initialized_data.c','void'):
        raise ValueError('MenuSupport4 requires actual Data1, with no output backfill')
    validate_live_module_pair(guests[1:],[c['module']for c in contexts[1:]],lookup[1:])
    return spec,contexts

def exercise(guests,lookup,out):
    spec,contexts=validate(guests,lookup)
    out=Path(out);out.mkdir(parents=True,exist_ok=True);saved=[];traces=[];primary=None
    try:
        for g,c in zip(guests,contexts):
            if hasattr(g,'gui_lifecycle_inputs'):raise ValueError('refusing existing GUI metadata alias')
            saved.append((g,dict(vars(g)),g.remote.read(*EXTRA_RAM)))
            g.gui_lifecycle_inputs={**c,'fresh_hardware_family':'GUI_lifecycle58'}
        with owned_scope(guests,lookup,out)as(adapters,spec,_),ExitStack()as cleanup:
            for index,g in enumerate(adapters):
                # owned_scope has already assigned the genuine per-VM module
                # context used by initialize/run_initialized_data.
                assert g.initialized_data_module is contexts[index]['module']
                t=Entries(g.remote,{lookup[index][n]:n for n in FAMILY_FUNCTIONS},
                    {lookup[0][f['name']]for f in spec['functions']}if index else set())
                g.remote=t;traces.append(t);cleanup.callback(t.close)
            rows=component(adapters,lookup,out,spec)
            assert len(rows)==84
            records=[];counts=collections.Counter()
            for row in rows:
                if row['function']==FAMILY_FUNCTIONS[2]+'+'+FAMILY_FUNCTIONS[3]:
                    calls=FAMILY_FUNCTIONS[2:]
                    record={**row,'function':FAMILY_FUNCTIONS[2],'component_subject':row['function'],'direct_subjects':list(calls)}
                else:
                    assert row['function']in FAMILY_FUNCTIONS[:2]
                    calls=(row['function'],);record={**row,'direct_subjects':list(calls)}
                counts.update(calls);records.append(record)
            assert counts=={FAMILY_FUNCTIONS[0]:15,FAMILY_FUNCTIONS[1]:65,FAMILY_FUNCTIONS[2]:4,FAMILY_FUNCTIONS[3]:4}
            entries=[dict(collections.Counter(e['function']for e in t.events))for t in traces]
            assert entries[1:]==entries[:1]*2 and all(entries[0].get(n,0)>0 for n in FAMILY_FUNCTIONS)
            (out/'real-provider-entry-counts.json').write_text(json.dumps(entries,indent=2)+'\n')
            (out/'actual-provider-entry-observations.json').write_text(json.dumps([t.events for t in traces])+'\n')
    except BaseException as error:primary=repr(error);raise
    finally:
        errors=[]
        for g,namespace,data in reversed(saved):
            try:
                g.remote.write(EXTRA_RAM[0],data);assert g.remote.read(*EXTRA_RAM)==data
                del g.gui_lifecycle_inputs
                assert vars(g).keys()==namespace.keys()and all(vars(g)[key]is value for key,value in namespace.items())
            except BaseException as error:errors.append(repr(error))
        (out/'caller-extra-RAM-and-namespace-lease.json').write_text(json.dumps({'primary_error':primary,'restored':not errors,'errors':errors,'RAM':EXTRA_RAM,'hardware_disposal_required':True},indent=2)+'\n')
        if errors and primary is None:raise RuntimeError(errors)
    return {'result':'PASS','cases':records,'case_count':84,'function_calls':88,'per_function':dict(counts),'intentional_differences':[],
        'frozen84_arguments_assertions_and_results_preserved':True,'actual_Data1_context_per_VM':True,
        'actual_provider_entry_counts':entries,'nested_provider_observations_are_not_extra_logical_calls':True,
        'guest_construction_build_loading_or_output_backfill':False,'physical_device':False,'NAND_opened':False}
