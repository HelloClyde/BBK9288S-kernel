"""Provide exact, already executed moved-module artifacts to host admission tests.

This copies real linker outputs after checking their hashes, profile, current
candidate and placement. It never creates symbols or substitutes code/results.
"""
from pathlib import Path
import argparse,hashlib,json,shutil
from oracle_module_placement import validate_moved_module_extents
ROOT=Path(__file__).resolve().parents[2]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text(encoding='utf8'))

def prepare(moved,ownership_receipt=None):
    moved=Path(moved).resolve();FW=ROOT/'firmware-rebuild';B=FW/'build/system-linked'
    profile=sha(FW/'profiles/system-c-recovery-9288s.json')
    main=load(B/'C/C-probe.json');module=load(moved/'C-probe.json');build=load(B/'system-C-build-validation.json')
    if main['profile_sha256']!=profile or module['profile_sha256']!=profile:raise ValueError('stale source profile in moved artifact')
    if build['output_sha256']!=sha(B/'kernel-system-C.bin'):raise ValueError('stale current candidate')
    if main['sha256']!=sha(B/'C/C-probe.bin')or module['sha256']!=sha(moved/'C-probe.bin'):raise ValueError('actual compiled module bytes differ')
    if (moved/'C-probe.bin').stat().st_size!=module['bytes']:raise ValueError('actual moved byte count differs')
    from oracle_module_ownership import static_plan,verify_recorded_ownership
    plan=static_plan(main,module);evidence=None
    if plan['virtual_extents_overlap']:
        receipt=Path(ownership_receipt)if ownership_receipt is not None else moved.parent/'module-ownership.json'
        evidence=verify_recorded_ownership(receipt,main,module,profile,build['output_sha256'])
        placement=plan
    else:placement=validate_moved_module_extents(main,module)
    destinations=[]
    for name in ('draw-moved','font-lifecycle-moved'):
        target=FW/'build'/name;target.mkdir(parents=True,exist_ok=True)
        for filename in ('C-probe.json','C-probe.bin'):
            source=moved/filename;output=target/filename
            if output.exists():
                if sha(output)!=sha(source):raise ValueError('refusing stale host fixture overwrite: '+str(output))
            else:shutil.copy2(source,output)
            if sha(output)!=sha(source):raise ValueError('artifact readback differs')
            destinations.append({'source':str(source),'destination':str(output),'sha256':sha(output)})
    report={'result':'PASS_EXACT_LINKER_ARTIFACTS_FOR_HOST_ADMISSION_TESTS',
      'current_kernel_sha256':build['output_sha256'],'profile_sha256':profile,'placement':placement,
      'moved_module_sha256':module['sha256'],'files':destinations,'metadata_or_code_synthesized':False,
      'recorded_ownership_evidence':evidence,'offline_host_admission_only':True,
      'firmware_code_changed':False,'whole_system_C_complete':False}
    (FW/'build/oracle-host-artifacts.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--moved',type=Path,default=ROOT/'firmware-rebuild/build/system-c-validation/moved')
    p.add_argument('--ownership-receipt',type=Path)
    a=p.parse_args();print(json.dumps(prepare(a.moved,a.ownership_receipt),indent=2))
