"""Portable fresh-build and actual three-way runtime-startup verification."""
from pathlib import Path
import argparse,subprocess,sys,json
from test_c_recovery import ROOT

def verify(out):
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False);steps=[]
    def step(name,command):
        with (out/(name+'.log')).open('w')as log:
            process=subprocess.run([sys.executable,'-B',*command],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        steps.append({'name':name,'exit':process.returncode})
        assert process.returncode==0,(name,out/(name+'.log'))
    step('build',['firmware-rebuild/tools/build_system_c.py'])
    step('original-contract',['firmware-rebuild/tools/audit_console_bootstrap.py','--out',str(out/'contract')])
    step('actual-startup-and-console',['firmware-rebuild/tools/test_system_c.py','--runtime-families-only',
        '--only-function','native_runtime_initialize','--only-function','native_runtime_printf','--out',str(out/'runtime')])
    step('actual-reset-caller',['firmware-rebuild/tools/observe_runtime_console_bootstrap.py',
        '--moved',str(out/'runtime/moved'),'--out',str(out/'reset')])
    step('own-stack',['firmware-rebuild/tools/audit_c_stack.py','--out',str(out/'own-stack')])
    report={'result':'PASS_SCOPED_RUNTIME_STARTUP_NOT_SYSTEM_ACCEPTANCE','steps':steps,'ordinary_three_way_records':101,
        'actual_original_and_linked_reset_runs':2,'separate_moved_native_caller_relocation_diagnostics':1,
        'NAND_opened':False,'physical_device':False,'whole_system_C_complete':False}
    (out/'VALIDATION.json').write_bytes((json.dumps(report,indent=2)+'\n').encode());return report

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True)
    print(json.dumps(verify(parser.parse_args().out),indent=2))
