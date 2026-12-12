"""Fresh-build portable data-producer checks; optional full original consumers."""
from pathlib import Path
import argparse,json,subprocess,sys
from test_c_recovery import ROOT

def verify(out,core_only=False):
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False);steps=[]
    def step(name,args):
        with (out/(name+'.log')).open('w')as log:
            run=subprocess.run([sys.executable,'-B',*args],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        steps.append({'name':name,'exit':run.returncode})
        assert run.returncode==0,(name,out/(name+'.log'))
    step('build',['firmware-rebuild/tools/build_system_c.py'])
    step('original-C-SDK-contract',['firmware-rebuild/tools/audit_initialized_data.py','--out',str(out/'contract')])
    for name in ('test_initialized_data_frontdoor.py','test_file_dialog_layout.py'):
        step(name,['-m','unittest','discover','-s','firmware-rebuild/tests','-p',name,'-v'])
    names=['native_runtime_initialize_data']
    if not core_only:names+=['native_runtime_initialize','native_runtime_printf','native_gui_font_InitRawFonts',
                            'native_gui_TextOutLen','native_gui_DrawTextEx','native_gui_FileDialog']
    command=['firmware-rebuild/tools/test_system_c.py','--runtime-families-only']
    for name in names:command+=['--only-function',name]
    step('actual-three-way',command+['--out',str(out/'runtime')])
    step('actual-data-reset',['firmware-rebuild/tools/observe_runtime_initialized_data.py','--moved',str(out/'runtime/moved'),'--out',str(out/'data-reset')])
    step('actual-console-reset',['firmware-rebuild/tools/observe_runtime_console_bootstrap.py','--moved',str(out/'runtime/moved'),'--out',str(out/'console-reset')])
    step('actual-typed-callbacks',['firmware-rebuild/tools/verify_typed_callbacks_runtime.py','--out',str(out/'typed-callbacks')])
    step('own-stack',['firmware-rebuild/tools/audit_c_stack.py','--out',str(out/'own-stack')])
    result={'result':'PASS_SCOPED_INITIALIZED_DATA_NOT_SYSTEM_ACCEPTANCE','steps':steps,'core_only':core_only,
        'expected_ordinary_three_way_records':4 if core_only else 1045,'full_original_consumers_run':not core_only,
        'natural_reset_runs_are_separate_from_ordinary_cases':True,'NAND_opened':False,'physical_device':False,
        'whole_system_C_complete':False}
    (out/'VALIDATION.json').write_bytes((json.dumps(result,indent=2)+'\n').encode());return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--core-only',action='store_true',help='Rebuild/core ABI+SDK/copy/callback/reset/stack only; full consumer matrices remain separate evidence.')
    args=parser.parse_args();print(json.dumps(verify(args.out,args.core_only),indent=2))
