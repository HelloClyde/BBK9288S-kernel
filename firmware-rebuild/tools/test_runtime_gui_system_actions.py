"""Caller-owned screen-stack and nonblocking GUI message consumers.

The complete event/audio/power closure is a separate ongoing task. These six
actual bodies have no unrecovered normal callee in this test domain.
"""
from contextlib import ExitStack
from pathlib import Path
import collections,json
from test_c_recovery import STOP
from gui_event_scope import owned_scope
from test_runtime_bitmap_expand import Entries
from oracle_module_ownership import _require,validate_live_module_pair
from gui_system_action_cases import NEW,TIMER_REPAIRS,screen_cases,message_cases
FAMILY_FUNCTIONS=NEW+TIMER_REPAIRS
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
VOID_CONTRACTS=(NEW[3],NEW[4],TIMER_REPAIRS[2])
REQUIRED_C_PROVIDERS=('native_runtime_initialize_data','native_gui_InitGUI','native_gui_hw_CopyBytes','native_runtime_malloc','native_runtime_free','native_gui_DefaultMainWinProc','native_time_BuildWindow','native_gui_CreateMainWindow','native_gui_TranslateMessage','native_gui_DispatchMessage','native_gui_lifecycle_AcquireEvents','native_ros_twai_flg','native_ros_set_flg')
EXTRA_EXERCISES=('exercise_messages',)
EXPECTED_COUNTS={'exercise':{'cases':11,'function_calls':11},'exercise_messages':{'cases':53,'function_calls':53}}
REQUIRED_FRESH_HARDWARE_GUESTS=True
DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True
GUEST_INPUT_CONTEXT='system_actions_inputs'
LABEL='GUI_system_actions6'
CONTRACTS=(
 (NEW[0],0x20369e4,0x2036a6a,'gui_system_screen_stack.c','unsigned char'),
 (NEW[1],0x2036a6a,0x2036b12,'gui_system_screen_stack.c','unsigned char'),
 (NEW[2],0x2036b4a,0x2036b80,'gui_system_screen_stack.c','int'),
 (NEW[3],0x2036c3a,0x2036c6c,'gui_system_screen_stack.c','void'),
 (NEW[4],0x203768c,0x20376b8,'gui_message_poll.c','void'),
 (NEW[5],0x2037a72,0x2037dc6,'gui_message_poll.c','int'))

def validate(guests,lookup):
    if len(guests)!=3 or len(lookup)!=3:raise ValueError('system actions require three owners')
    contexts=[getattr(g,GUEST_INPUT_CONTEXT,None)for g in guests]
    for i,(g,c)in enumerate(zip(guests,contexts)):
        if not isinstance(c,dict)or set(c)!={'profile','module','kernel','breakpoints','fresh_hardware_family'}:raise ValueError('precise system-actions context required')
        if c['fresh_hardware_family']!=LABEL or set(c['breakpoints'])!={STOP}:raise ValueError('dedicated system-actions family/STOP differs')
        if _require(g,c['module'],lookup[i]).index!=i:raise ValueError('system actions implementation order differs')
    spec=contexts[0]['profile']
    if any(c['profile']is not spec for c in contexts):raise ValueError('system actions profile identity differs')
    table={f['name']:f for f in spec['functions']}
    for name,start,end,source,result in CONTRACTS:
        row=table.get(name)
        if row is None or(int(row['start'],0),int(row['end'],0),row['source'],row['return'])!=(start,end,source,result):raise ValueError('system actions exact original ABI differs: '+name)
    if not set(REQUIRED_C_PROVIDERS)<=table.keys():raise ValueError('system actions actual dependencies incomplete')
    for alias in('resource_backend_PushScreen','resource_backend_PopScreen','native_launcher_backend_task_window','listbox_backend_WaitPainted'):
        if alias in spec['imports']:raise ValueError('system action left as numeric native import '+alias)
    validate_live_module_pair(guests[1:],[c['module']for c in contexts[1:]],lookup[1:])
    return spec,contexts

def _run(guests,lookup,out,messages):
    spec,contexts=validate(guests,lookup);out=Path(out);out.mkdir(parents=True,exist_ok=True);saved=[];traces=[];primary=None
    try:
        for g,c in zip(guests,contexts):
            if hasattr(g,'gui_event_inputs'):raise ValueError('refusing preexisting event metadata alias')
            saved.append((g,dict(vars(g))));g.gui_event_inputs={**c,'fresh_hardware_family':'GUI_event28'}
        with owned_scope(guests,lookup,out)as(adapters,spec,_),ExitStack()as cleanup:
            if messages:
                from test_gui_fillbox import frame_contracts
                from gui_bitmap_trace import BitmapGuest
                for i,g in enumerate(adapters):g.fillbox_inputs={'profile':spec,'module':contexts[i]['module']}
                frames=frame_contracts(adapters,lookup);active=[]
                for i,g in enumerate(adapters):
                    a=BitmapGuest(g,lookup[i],frames[i],{STOP});cleanup.callback(a.remote.close)
                    a.lifecycle_known_classes={};a.initialized_data_module=contexts[i]['module'];active.append(a)
                    for name in FAMILY_FUNCTIONS+REQUIRED_C_PROVIDERS:
                        a.remote.positive[lookup[i][name]]=name;a.remote.add(lookup[i][name])
                    for alias,value in spec['imports'].items():
                        at=int(value,0)
                        if 0x2000e54<=at<0x2099016 and at not in a.remote.positive:a.remote.positive[at]='native-import:'+alias;a.remote.add(at)
                    a.remote.guards(({lookup[0][f['name']]for f in spec['functions']}if i else set())|{0x74,0x1584})
                    traces.append(a.remote)
                rows,counts=message_cases(active,lookup,out,spec,traces)
                events=[t.real_entries for t in traces]
                (out/'actual-packed-frame-DMA-lifetime.json').write_text(json.dumps([dict(frame=t.frame,retired=t.retired,DMA=t.dmas,exact_pointer_identities=t.raw_normalizations)for t in traces])+'\n')
            else:
                for i,g in enumerate(adapters):
                    names={lookup[i][name]:name for name in FAMILY_FUNCTIONS+REQUIRED_C_PROVIDERS}
                    for alias,value in spec['imports'].items():
                        at=int(value,0)
                        if 0x2000e54<=at<0x2099016 and at not in names:names[at]='native-import:'+alias
                    trace=Entries(g.remote,names,({lookup[0][f['name']]for f in spec['functions']}if i else set())|{0x74,0x1584})
                    g.remote=trace;traces.append(trace);cleanup.callback(trace.close)
                rows,counts=screen_cases(adapters,lookup,out,spec,traces);events=[t.events for t in traces]
            actual=[dict(collections.Counter(e['function']for e in es))for es in events]
            assert actual[1:]==actual[:1]*2,'actual C provider entries differ'
            assert all(not name.startswith('native-import:')for c in actual for name in c),'normal system action reached numeric native backend'
            assert all(actual[0].get(name,0)>0 for name in counts),'logical subject did not really execute'
            (out/'actual-provider-entry-counts.json').write_text(json.dumps(actual,indent=2)+'\n')
            (out/'actual-provider-entry-observations.json').write_text(json.dumps(events)+'\n')
    except BaseException as e:primary=repr(e);raise
    finally:
        errors=[]
        for g,namespace in reversed(saved):
            try:
                del g.gui_event_inputs
                assert vars(g).keys()==namespace.keys()and all(vars(g)[k]is v for k,v in namespace.items())
            except BaseException as e:errors.append(repr(e))
        (out/'caller-namespace-lease.json').write_text(json.dumps(dict(primary_error=primary,errors=errors,restored=not errors,hardware_disposal_required=True),indent=2)+'\n')
        if errors and primary is None:raise RuntimeError(errors)
    return dict(result='PASS',cases=rows,case_count=len(rows),function_calls=sum(counts.values()),per_function=dict(counts),intentional_differences=[],actual_provider_entry_counts=actual,no_numeric_native_backend_reached=True,actual_ROS_queue_wait_and_C_window_callbacks=messages,host_return_PC_or_pixel_fixtures=False,complete_GUI5_power_audio_closure_claimed=False,physical_device=False,NAND_opened=False)

def exercise(guests,lookup,out):return _run(guests,lookup,out,False)
def exercise_messages(guests,lookup,out):return _run(guests,lookup,out,True)
