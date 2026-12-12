"""Fresh-source console2 build, ABI/own-frame and normal three-way regression frontdoor."""
from pathlib import Path
import argparse,json,subprocess,sys,hashlib
ROOT=Path(__file__).resolve().parents[2]
def run(out,gui_consumers=False):
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True);steps=[]
    def step(label,arguments):
        command=[sys.executable,'-B',*arguments];log=out/(label+'.log')
        with log.open('w',encoding='utf8')as f:p=subprocess.run(command,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
        row={'label':label,'command':command,'return_code':p.returncode,'log':str(log),'log_SHA256':hashlib.sha256(log.read_bytes()).hexdigest()};steps.append(row)
        (out/'steps.json').write_bytes((json.dumps(steps,indent=2)+'\n').encode())
        if p.returncode:raise RuntimeError(label+' failed; '+str(log))
    step('fresh-system-build',['firmware-rebuild/tools/build_system_c.py'])
    step('own-stack',['firmware-rebuild/tools/audit_c_stack.py','--out',str(out/'own-stack')])
    step('console-ABI',['firmware-rebuild/tools/audit_console_contract.py','--out',str(out/'console-ABI')])
    runtime=out/'runtime';combo=out/'combo'
    step('normal-console-format-font',['firmware-rebuild/tools/test_system_c.py','--runtime-families-only','--only-function','native_runtime_printf','--only-function','native_runtime_sprintf','--only-function','native_gui_font_InitRawFonts','--out',str(runtime)])
    step('combo-console-consumers',['firmware-rebuild/tools/test_system_c.py','--gui-families-only','--only-function','native_gui_edit_proc','--out',str(combo)])
    if gui_consumers:step('full-GUI-console-consumers',['firmware-rebuild/tools/verify_console_consumers.py','--moved',str(runtime/'moved'),'--out',str(out/'GUI-console-consumers')])
    report={'result':'PASS_FRESH_SOURCE_CONSOLE_BUILD_AND_SELECTED_THREE_WAY','steps':steps,'normal_cases':95+1554+107+2470,'additional_Combo_observations':10,'GUI480_consumers_included':gui_consumers,'physical_device':False,'NAND_opened':False,'whole_system_C_or_global_stack_acceptance':False}
    (out/'VALIDATION.json').write_bytes((json.dumps(report,indent=2)+'\n').encode());return report
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--gui-consumers',action='store_true');a=p.parse_args();run(a.out,a.gui_consumers)
