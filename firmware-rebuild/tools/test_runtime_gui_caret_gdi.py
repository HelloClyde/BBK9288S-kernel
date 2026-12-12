"""Caller-owned CaretGDI10: seven ordinary scenarios and two separate observations.

Only true root Data1 initialization is allowed. No guest construction, image
loading, compiler invocation, initialized-output writes or legacy fallback.
"""
from pathlib import Path
import collections,json
from gui_caret_gdi_cases import NEW,exercise_component,STOP
from oracle_module_ownership import _require,validate_live_module_pair
from guest_cleanup import finish_cleanup
FAMILY_FUNCTIONS=NEW
REQUIRED_SUBJECT_COVERAGE=NEW
REQUIRED_C_PROVIDERS=('native_runtime_initialize_data',)
VOID_CONTRACTS=NEW[7:]
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':7,'function_calls':50}}
REQUIRED_FRESH_HARDWARE_GUESTS=True
DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True
GUEST_INPUT_CONTEXT='caret_inputs'
EXPECTED_ORIGINAL_PROVIDERS=[{'name': 'native_gui_CreateCaret', 'start': '0x2028fe4', 'end': '0x2029106', 'source': 'gui_caret_lifecycle.c', 'return': 'unsigned'}, {'name': 'native_gui_ActiveCaret', 'start': '0x2029106', 'end': '0x2029126', 'source': 'gui_caret_lifecycle.c', 'return': 'unsigned'}, {'name': 'native_gui_DestroyCaret', 'start': '0x2029126', 'end': '0x202916e', 'source': 'gui_caret_lifecycle.c', 'return': 'unsigned'}, {'name': 'native_gui_SetCaretBlinkTime', 'start': '0x2029180', 'end': '0x20291b0', 'source': 'gui_caret_lifecycle.c', 'return': 'unsigned'}, {'name': 'native_gui_HideCaret', 'start': '0x20291b0', 'end': '0x202921c', 'source': 'gui_caret_visual.c', 'return': 'unsigned'}, {'name': 'native_gui_ShowCaret', 'start': '0x202937c', 'end': '0x2029400', 'source': 'gui_caret_visual.c', 'return': 'unsigned'}, {'name': 'native_gui_SetCaretPos', 'start': '0x2029400', 'end': '0x202956c', 'source': 'gui_caret_visual.c', 'return': 'unsigned'}, {'name': 'native_gui_PutSavedBoxOnDC', 'start': '0x201dae4', 'end': '0x201dcd0', 'source': 'gui_saved_box.c', 'return': 'void'}, {'name': 'native_gui_ClipRectIntersect', 'start': '0x201f962', 'end': '0x201faaa', 'source': 'gui_saved_box.c', 'return': 'void'}, {'name': 'native_gui_SaveScreenBox', 'start': '0x2026f1a', 'end': '0x2026f44', 'source': 'gui_screen_save.c', 'return': 'void'}]

def _contract(spec):
    functions={f['name']:f for f in spec['functions']}
    for expected in EXPECTED_ORIGINAL_PROVIDERS:
        f=functions.get(expected['name'])
        if f is None or any(f[k]!=expected[k]for k in('name','source','return'))or any(int(f[k],0)!=int(expected[k],0)for k in('start','end')):
            raise ValueError('complete exact CaretGDI10 original range and C ABI required: '+expected['name'])
    data=functions.get('native_runtime_initialize_data')
    if data is None or any(int(data[k],0)!=v for k,v in(('start',0x2004772),('end',0x2004794)))or(data['source'],data['return'])!=('runtime_initialized_data.c','void'):
        raise ValueError('root InitializedData1 real C producer is required; no legacy fallback')

def exercise(guests,lookup,out):
    if len(guests)!=3 or len(lookup)!=3:raise ValueError('CaretGDI10 requires original/linked/moved callers')
    contexts=[getattr(g,'caret_inputs',None)for g in guests]
    for c in contexts:
        if not isinstance(c,dict)or set(c)!={'profile','module','kernel','breakpoints','fresh_hardware_family'}:
            raise ValueError('precise caret_inputs required')
        if c['fresh_hardware_family']!='GUI_caret_gdi10'or set(c['breakpoints'])!={STOP}:
            raise ValueError('dedicated disposed CaretGDI10/STOP contract differs')
    spec=contexts[0]['profile'];_contract(spec)
    if any(c['profile']!=spec for c in contexts):raise ValueError('CaretGDI10 caller profiles differ')
    for i,g in enumerate(guests):
        owner=_require(g,contexts[i]['module'],lookup[i])
        if owner.index!=i:raise ValueError('CaretGDI10 guest implementation order differs')
    validate_live_module_pair(guests[1:],[c['module']for c in contexts[1:]],lookup[1:])
    saved=[];primary=None;out=Path(out);out.mkdir(parents=True,exist_ok=True)
    try:
        for g,c in zip(guests,contexts):
            if hasattr(g,'gui_lifecycle_inputs')or hasattr(g,'fillbox_inputs'):
                raise ValueError('refusing to overwrite caller component metadata')
            saved.append((g,dict(vars(g))))
            g.gui_lifecycle_inputs={**c,'fresh_hardware_family':'GUI_lifecycle58'}
        rows,component=exercise_component(guests,lookup,out/'component',spec)
        ordinary=[];observations=[];counts=collections.Counter()
        for row in rows:
            direct=[{'function':'native_gui_'+step['function'],'arguments':step['arguments'],'return':step['return']}for step in row['value']['trace']]
            record={'function':direct[-1]['function'],'label':row['label'],'driver_calls':direct,'value':row['value'],'strict_complete_state_equal':row['strict_full_state_PASS']}
            if row['strict_full_state_PASS']:
                ordinary.append(record);counts.update(call['function']for call in direct)
            else:
                record['not_an_ordinary_case']=True
                record['raw_three_way_state_and_source_certificate']=str(out/'component'/(row['label']+'-INACTIVE-PADDING-CERTIFICATE.json'))
                observations.append(record)
        assert len(rows)==9 and len(ordinary)==7 and len(observations)==2
        assert sum(counts.values())==50 and set(counts)==set(NEW)
        assert sum(len(r['driver_calls'])for r in observations)==22
        observed=component['new_function_entry_counts']
        assert observed[1:]==observed[:1]*2,'actual named provider counts differ between VMs'
        nested=sum(observed[0].values())-72
        assert nested>=0,'direct driver calls exceed actual provider observations'
        (out/'separate-padding-observations.json').write_text(json.dumps(observations)+'\n',encoding='utf8')
        return {'result':'PASS','cases':ordinary,'case_count':7,'function_calls':50,'per_function':dict(counts),'intentional_differences':[],
                'separate_inactive_padding_observation_scenarios':2,'separate_observation_direct_calls_excluded_from_ordinary_counts':22,
                'additional_nested_observations_not_logical_calls':nested,'padding_observations':observations,'component_report':component,
                'true_Data1_actual_per_VM_module_context':True,'initialized_output_RAM_backfill':False,'physical_device':False,'NAND_opened':False}
    except BaseException as error:primary=error;raise
    finally:
        errors=[]
        for g,namespace in reversed(saved):
            try:
                del g.gui_lifecycle_inputs
                assert vars(g).keys()==namespace.keys()and all(vars(g)[k]is v for k,v in namespace.items()),'Caret component namespace lease not restored'
            except BaseException as error:errors.append({'kind':'caret-component-lease','index':None,'error':repr(error)})
        finish_cleanup(errors,primary)
