"""Complete Time40: caller-owned original/linked/moved guests, no NAND."""
from contextlib import contextmanager
from gui_actual_font_input import input_scope as actual_font_input_scope
from gui_actual_font_input import RANGES as FONT_INPUT_RANGES
from pathlib import Path
import json
from test_c_recovery import STACK
from fs_stream_oracle_common import REQUIRED_GUEST_QEMU_ARGS
from time_settings_oracle_common import TimeGuest,DATA,STATE
from time_settings_cases_state import exercise_pure
from time_settings_cases_gui import TimeGuiGuest,exercise as gui_cases,F,HEAP,HEAP_SIZE,FRAMEBUFFER,FRAMEBUFFER_SIZE
from time_settings_native_bridges import actual_native_GDI_C_calls
from time_settings_image_inputs import restore_SDK_words
DATASET=json.loads((Path(__file__).parent/'fixtures/time-settings-family.json').read_text())
FAMILY_FUNCTIONS=tuple(n for n,r in DATASET['functions'])
VOID_CONTRACTS=tuple(n for n,r in DATASET['functions']if r=='void')
SOURCE_GROUP=tuple(DATASET['sources']);REQUIRED_C_PROVIDERS=tuple(DATASET['required_C_providers'])
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
from gui_actual_font_input import REQUIRED as GUI_FONT_REQUIRED_C_PROVIDERS
REQUIRED_C_PROVIDERS=tuple(dict.fromkeys((*REQUIRED_C_PROVIDERS,*GUI_FONT_REQUIRED_C_PROVIDERS)))
EXTRA_EXERCISES=('exercise_gui',)
EXPECTED_COUNTS={'exercise':{'cases':572,'function_calls':572},'exercise_gui':{'cases':107,'function_calls':107}}
SCRATCH=((F.BASE,F.SIZE),(F.G,F.GS),(F.K,F.KS),(HEAP,HEAP_SIZE),(FRAMEBUFFER,FRAMEBUFFER_SIZE),(DATA,256),
 (0x2306ff8,40),(0x3fdd,1),(0,256),(0x2380000,16),(0x22f8554,28),(0x2319a00,0xb00),
 (0x231a790,20),(0x2268278,4),(STACK-0x4000,0x4100),(0x27ed000,0x1020),(0x27ff020,2),(0x27d0000,0x100),
 (0x2000a5c,4),(0x21e8b64,4))
SCRATCH+=FONT_INPUT_RANGES
@contextmanager
def adapters_for(guests,lookup,out,*,gui):
 with actual_font_input_scope(guests,lookup,out):
     assert len(guests)==len(lookup)==3
     rows=[dict(row)for row in lookup];rows[0]['native_time_settings_API']=rows[0]['native_time_settings']
     for name in (*FAMILY_FUNCTIONS,*REQUIRED_C_PROVIDERS):assert all(name in r for r in rows),name
     if gui:
         assert all('native_time_settings_API'in r for r in rows),'driver must expose the ordinary C int(void) adapter symbol, without counting it as an original entry'
         for g in guests:assert all(a in g.process.args for a in REQUIRED_GUEST_QEMU_ARGS)
     saved=[[(at,g.remote.read(at,n))for at,n in SCRATCH]for g in guests];adapters=[]
     spec={'functions':[{'name':n,'return':r}for n,r in DATASET['functions']]}
     try:
         cls=TimeGuiGuest if gui else TimeGuest
         for i,g in enumerate(guests):adapters.append(cls(g,rows[i],rows[0],i,spec))
         if gui:
             with actual_native_GDI_C_calls(adapters,rows,out):yield adapters,rows
         else:yield adapters,rows
     finally:
         for g in adapters:restore_SDK_words(g);g.close();assert not g.remote.active
         for raw,regions in zip(guests,saved):
             for at,data in reversed(regions):raw.remote.write(at,data)
def exercise(guests,lookup,out):
    with adapters_for(guests,lookup,out,gui=False)as (adapters,rows):result=exercise_pure(adapters,rows,out)
    result['function_calls']=sum(result['per_function'].values());assert result['case_count']==result['function_calls']==572
    return result
def exercise_gui(guests,lookup,out):
    with adapters_for(guests,lookup,out,gui=True)as (adapters,rows):
        result=gui_cases(adapters,rows,out)
        result['component_RTC_dependency_contracts']=[g.RTC_component_contracts for g in adapters]
        result['RTC_algorithms_executed_here']=False
        result['actual_formatter_contracts']=[g.formatter_contract for g in adapters]
        result['actual_formatter_entries']=[g.formatter_entries for g in adapters]
        if adapters[0].formatter_contract is not None:assert all(g.formatter_entries for g in adapters),'real Time formatter chain was not observed'
        result['component_Alarm_dependency_contracts']=[g.Alarm_component_contracts for g in adapters]
        result['Alarm_algorithms_executed_here']=False
        result['real_Alarm_Time_FS_RTC_chain_validated_by']='separate dedicated Alarm_service.exercise_natural'
        result['real_RTC_and_Time_FS_consumers_validated_by']='separate dedicated RTC_driver family'
        ledger=[getattr(g,'sdk_input_ledger',[])for g in adapters]
        (Path(out)/'SDK-ROM-input-validation.json').write_text(json.dumps(ledger,indent=2)+'\n')
    result['function_calls']=sum(result['per_function'].values());assert result['case_count']==result['function_calls']==107
    return result
