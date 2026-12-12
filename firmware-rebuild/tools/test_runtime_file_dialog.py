"""FileDialog25: actual C GUI/FS/heap; explicit external controls/render/IME.

Caller owns stopped guests and image loading. Generated FAT is RAM-only; no
NAND is opened. All25 subjects are invoked at their own entry, independently
of callback/dependency hits. Message loops and callbacks also execute.
"""
from contextlib import contextmanager
from pathlib import Path
import json
from file_dialog_scenarios import FAMILY_FUNCTIONS,raw_paths,raw_messages
import file_dialog_oracle as O
from fs_attributes_cache_common import require_explicit_RTC
from fs_stream_oracle_common import REQUIRED_GUEST_QEMU_ARGS

VOID_CONTRACTS=('native_gui_FDlg_MemFree','native_gui_FileDlgInit')
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
REQUIRED_C_PROVIDERS=FAMILY_FUNCTIONS+('native_gui_DialogBoxIndirectParam','native_gui_CreateMainWindow',
    'native_gui_SendMessage','native_gui_GetMessage','native_gui_EndDialog','native_gui_DestroyMainWindow',
    'native_gui_BeginPaint','native_gui_EndPaint','native_gui_RegisterWindowClass','native_gui_static_register',
    'native_runtime_malloc','native_runtime_free','native_heap_allocate','native_heap_release','native_ros_twai_sem',
    'native_ros_sig_sem','native_runtime_strlen','native_runtime_memcpy','native_fs_findfirst','native_fs_findnext',
    'native_fs_findclose','native_fs_access')
EXTRA_EXERCISES=('exercise_messages',)
EXPECTED_COUNTS={'exercise':{'cases':182,'function_calls':182},'exercise_messages':{'cases':87,'function_calls':128}}


def validate_inputs(guests,lookup):
    if len(guests)!=3 or len(lookup)!=3:raise ValueError('FileDialog needs factory/linked/moved callers')
    for name in REQUIRED_C_PROVIDERS:
        if any(name not in row for row in lookup):raise ValueError('missing actual FileDialog C provider: '+name)
        if not all(isinstance(row[name],int)and row[name]>0 for row in lookup):raise ValueError('invalid provider entry: '+name)
        if lookup[1][name]==lookup[0][name]or lookup[2][name]==lookup[0][name]:raise ValueError('factory alias used as FileDialog C provider: '+name)
    for index,row in enumerate(lookup):
        if set(row.values())&O.BACKENDS:raise ValueError('a FileDialog external fixture now replaces an actual C provider: '+str(index))


@contextmanager
def path_subject_lease(guests,lookup):
    """Add only our exact guards/void entries; retain caller set identities."""
    saved=[];installed=[]
    try:
        for index,g in enumerate(guests):
            present=hasattr(g,'void_entries');original=getattr(g,'void_entries',None)
            saved.append((g,present,original,set(original or())))
            if not present:g.void_entries=set()
            g.void_entries.update(lookup[index][name]for name in VOID_CONTRACTS)
            if index:
                for pc in {at for name,at in lookup[0].items()if name in lookup[index]and lookup[index][name]!=at}:
                    assert g.remote.command(f'Z0,{pc:x},2')=='OK';installed.append((g.remote,pc))
        yield
    finally:
        for remote,pc in reversed(installed):assert remote.command(f'z0,{pc:x},2')=='OK'
        for g,present,original,contents in saved:
            if present:original.clear();original.update(contents);g.void_entries=original
            else:del g.void_entries


def checked(result,which):
    result['result']='PASS'
    expected=EXPECTED_COUNTS[which]
    assert result['case_count']==expected['cases']and result['function_calls']==expected['function_calls'],(which,result['case_count'],result['function_calls'])
    assert set(result['per_function'])<=set(FAMILY_FUNCTIONS)
    result['counting']={'calls':'explicit selected subject entry invocations only','implicit_callback_or_dependency_hits_counted':False,
                        'setup_and_post_success_cleanup_counted':False}
    result['intentional_differences']=[]
    return result


def exercise(guests,lookup,out):
    validate_inputs(guests,lookup)
    direct=[]
    class Recorder:
        def __init__(self,guest,index):self.guest=guest;self.index=index;self.remote=guest.remote
        def run(self,address,args,**kwargs):
            result=self.guest.run(address,args,**kwargs)
            names=[n for n in FAMILY_FUNCTIONS if lookup[self.index][n]==address]
            if names:direct.append({'implementation':self.index,'function':names[0],'address':hex(address),'arguments':args,'invocation':'actual-caller-guest.run'})
            return result
    with path_subject_lease(guests,lookup):result=checked(raw_paths([Recorder(g,i)for i,g in enumerate(guests)],lookup,Path(out)),'exercise')
    assert len(direct)==3*result['function_calls']
    (Path(out)/'direct-entry-addresses.json').write_text(json.dumps(direct,indent=2)+'\n')
    return result


def exercise_messages(guests,lookup,out):
    validate_inputs(guests,lookup);require_explicit_RTC(guests)
    from gui_actual_font_input import input_scope as actual_font_input_scope
    with actual_font_input_scope(guests,lookup,Path(out)):
        return checked(raw_messages(guests,lookup,Path(out)),'exercise_messages')
