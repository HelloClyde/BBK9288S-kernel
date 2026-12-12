"""Check all oracle interfaces and actual void contracts without starting QEMU."""
from pathlib import Path
import hashlib,json
from test_system_c import ROOT,additional_GUI_batches
from test_runtime_families import exercise_families
def main():
    profile=ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json'
    spec=json.loads(profile.read_text(encoding='utf-8'))
    runtime=exercise_families(None,None,None,spec,preflight_only=True)
    gui=additional_GUI_batches(None,None,None,spec,preflight_only=True)
    report={'result':'PASS_STATIC_ORACLE_METADATA_ONLY','profile_sha256':hashlib.sha256(profile.read_bytes()).hexdigest(),
        'runtime':runtime,'GUI':gui,'firmware_execution_cases':0,'NAND_opened':False,'physical_device':False}
    out=ROOT/'firmware-rebuild/build/oracle-metadata-preflight.json';out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'result':report['result'],'runtime_families':len(runtime),'GUI_families':len(gui),'firmware_execution_cases':0}))
if __name__=='__main__':main()
