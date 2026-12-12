"""Complete resource32 service: original/linked/moved caller-owned guests.

The driver loads modules, supplies the real RTC/icount arguments and sets each
guest's void_entries from its actual profile. Only logical blocks, named
unrecovered renderer/IME/MessageBox services and external control
callbacks have fixtures. Every recovered GUI/FS/ROS/heap/soft provider executes.
"""
from contextlib import contextmanager
from gui_actual_font_input import input_scope as actual_font_input_scope
from gui_actual_font_input import RANGES as FONT_INPUT_RANGES
from pathlib import Path
import collections,hashlib,json
from test_c_recovery import STACK
from fs_stream_oracle_common import actual_RTC_bridges,REQUIRED_GUEST_QEMU_ARGS
from resource_manager_native_bridges import actual_native_GDI_C_calls
from resource_manager_oracle_common import ResourceGuest,HEAP,HEAP_SIZE,F
from resource_manager_cases import exercise_cases
from resource_manager_safety import exercise as safety_cases
DATA=json.loads((Path(__file__).parent/'fixtures/resource-family.json').read_text())
FAMILY_FUNCTIONS=tuple(n for n,_ in DATA['functions'])
VOID_CONTRACTS=tuple(n for n,r in DATA['functions']if r=='void')
SOURCE_GROUP=tuple(DATA['sources']);REQUIRED_C_PROVIDERS=tuple(DATA['required_C_providers'])
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
from gui_actual_font_input import REQUIRED as GUI_FONT_REQUIRED_C_PROVIDERS
REQUIRED_C_PROVIDERS=tuple(dict.fromkeys((*REQUIRED_C_PROVIDERS,*GUI_FONT_REQUIRED_C_PROVIDERS)))
EXTRA_EXERCISES=('exercise_safety',)
EXPECTED_COUNTS={'exercise':{'cases':211,'function_calls':211},'exercise_safety':{'cases':0,'function_calls':0,'intentional_differences':5}}
PHASES=('pure','paint','lists','gui','files','walk','selection','loops','dialogs','registry')
SCRATCH=((F.BASE,F.SIZE),(F.G,F.GS),(F.K,F.KS),(HEAP,HEAP_SIZE),(0x2760000,0xc000),
 (0x2307000,0x1000),(0x2308840,0x354),(0x2319a00,0xb00),(0x231a790,20),(0x2391878,26),
 (0x22f8554,28),(0x22f8b74,44),(0x2380000,16),(0x2380248,16),(0x226814c,4),(0x2268278,4),
 (0,256),(STACK-0x4000,0x4020),(0x27ed000,0x1020),(0x27ff020,2),(0x27d0000,0x100))

def install_observers(adapters,lookup):
    """Real entry/PUSH execution; raw local/register diagnostic ledger separate."""
    for i,g in enumerate(adapters):
        for name in ['native_resource_ScanDirectoryCounts','native_runtime_malloc','native_runtime_free','native_fs_chdir','native_fs_findfirst','native_fs_findnext']:
            def observe(r,v,name=name,g=g):
                row={'observe':'diagnose-'+name,'args':v[6:10]}
                if name in ['native_fs_chdir','native_fs_findfirst']:row['path']=g.cstring(v[6]).hex()
                return row
            g.observers[lookup[i][name]]=observe

SCRATCH+=FONT_INPUT_RANGES
@contextmanager
def adapters_for(guests,lookup,out,*,observe=True):
 with actual_font_input_scope(guests,lookup,out):
     assert len(guests)==len(lookup)==3
     for name in (*FAMILY_FUNCTIONS,*REQUIRED_C_PROVIDERS):assert all(name in row for row in lookup),name
     # This is a required deterministic RTC input, not a global Guest patch.
     for g in guests:
         command=list(g.process.args)
         assert all(argument in command for argument in REQUIRED_GUEST_QEMU_ARGS)
     saved=[[(at,g.remote.read(at,size))for at,size in SCRATCH]for g in guests];adapters=[];completed=False
     spec={'functions':[{'name':n,'return':r}for n,r in DATA['functions']]}
     try:
         for i,g in enumerate(guests):adapters.append(ResourceGuest(g,lookup[i],lookup[0],spec,i))
         if observe:install_observers(adapters,lookup)
         with actual_RTC_bridges(adapters,lookup,out),actual_native_GDI_C_calls(adapters,lookup,out):yield adapters
         completed=True
     finally:
         Path(out).mkdir(parents=True,exist_ok=True)
         (Path(out)/'actual-formatter-consumer-chain.json').write_text(json.dumps({
             'result':'PASS'if completed else'FAILED_SCOPE_CLEANED',
             'formatter_contracts':[g.formatter_contract for g in adapters],
             'actual_entries':[g.formatter_entries for g in adapters],
             'dependency_observers_added_to_case_counts':False,
             'old_formatter_body_guards_retained':True,
             'formatter_result_fixture':False},indent=2)+'\n',encoding='utf8')
         for g in adapters:g.close();assert not g.remote.active
         for g,rows in zip(guests,saved):
             for at,data in reversed(rows):g.remote.write(at,data)

def exercise(guests,lookup,out):
    counts=collections.Counter();cases=[];reports={};out=Path(out);out.mkdir(parents=True,exist_ok=True)
    with adapters_for(guests,lookup,out)as adapters:
        for phase in PHASES:
            (out/'family-progress.json').write_text(json.dumps({'phase':phase,'completed':len(cases),'state':'running'},indent=2)+'\n')
            result=exercise_cases(adapters,lookup,out/phase,phase);assert result['result']=='PASS'
            counts.update(result['per_function']);cases.extend(result['cases']);reports[phase]=result['case_count']
            (out/'family-progress.json').write_text(json.dumps({'phase':phase,'completed':len(cases),'state':'phase-PASS'},indent=2)+'\n')
    assert len(cases)==sum(counts.values())==211 and set(counts)==set(FAMILY_FUNCTIONS)
    return {'result':'PASS','cases':cases,'case_count':len(cases),'per_function':dict(counts),'function_calls':sum(counts.values()),
        'phase_counts':reports,'scope':{'caller_owned_guests_loading_and_void_contracts':True,'no_NAND_or_devices':True,
            'real_SDK_indirect_calls':5,'only_explicit_unrecovered_interfaces_have_result_fixtures':True,
            'ordinary_saved_R0_R3_R15_SP_ABI_not_full21_or_private_flags':True,'old_recovered_provider_guards_all_C_guests':True,
            'named_public_RAM_heap_disk_events_strict':True,'diagnostic_unused_registers_and_local_addresses_separate':True,
            'only_typed_proved_live_callback_fields_relocation_normalized':True,'all_owned_breakpoints_and_CALL_edits_restored':True}}

def exercise_safety(guests,lookup,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    with adapters_for(guests,lookup,out,observe=False)as adapters:report=safety_cases(adapters,lookup,out)
    observations=report['observations'];assert len(observations)==5
    assert all(row.get('function')in FAMILY_FUNCTIONS and row.get('label')for row in observations)
    return {'result':'PASS','cases':[],'case_count':0,'per_function':{},'function_calls':0,'intentional_differences':observations,
        'scope':'Explicit native unsafe prefixes versus independent C corrections; zero ordinary factory equivalence calls.'}
