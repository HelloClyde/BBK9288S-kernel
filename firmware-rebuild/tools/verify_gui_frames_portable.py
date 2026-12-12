"""Replay a fresh frame candidate from explicit pinned external dependencies.
The source archive contains all portable tools. Output must be a new directory.
No private analysis paths, object cache or target NAND/device is used.
"""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2];F=ROOT/'firmware-rebuild';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--original',type=Path,required=True);p.add_argument('--toolchain',type=Path,required=True);p.add_argument('--qemu',type=Path,required=True);p.add_argument('--sdk-include',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();O=a.out.resolve();O.mkdir(parents=True,exist_ok=False)
env=dict(os.environ);env.update(BBK9288S_SOURCE=str(a.original.resolve()),BBK9288S_TOOLCHAIN=str(a.toolchain.resolve()),BBK9288S_QEMU=str(a.qemu.resolve()),BBK9288S_SDK_INCLUDE=str(a.sdk_include.resolve()))
for key in ['CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','OBJC_INCLUDE_PATH','CLANG_RESOURCE_DIR']:env.pop(key,None)
r={'result':'IN_PROGRESS','source_root':str(ROOT),'steps':[],'accepted':False,'whole_system_C_complete':False,'physical_device':False,'NAND_opened':False}
def dump():(O/'portable-validation.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf8')
def run(name,cmd):
    log=O/(name+'.log');print('RUN '+name,flush=True);start=time.monotonic()
    with log.open('wb')as stream:q=subprocess.run(cmd,cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT)
    r['steps'].append({'name':name,'command':cmd,'exit':q.returncode,'seconds':time.monotonic()-start,'log':str(log),'log_SHA256':sha(log)});dump()
    if q.returncode:raise RuntimeError(name+' failed; see '+str(log))
    print('PASS '+name,flush=True)
try:
    assert sha(a.original)=='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
    assert sha(a.toolchain/'bin/clang.exe')=='14b9f8f64aa8f4d5791411fb6806e6496c648bdabbbaf34b8e1d5a6cd5344a6e'
    assert sha(a.qemu)=='b6fba0350f667b15147bdd2f7a5c7f17c3b22213abc15f45658d3744c6a8071c'
    manifest=json.loads((ROOT/'SOURCE-FREEZE.json').read_text(encoding='utf8'))
    for name,digest in manifest['files'].items():assert sha(ROOT/name)==digest,'source differs '+name
    expected=json.loads((F/'profiles/gui-frames-sdk-inputs.json').read_text(encoding='utf8'))['files'];actual={p.relative_to(a.sdk_include).as_posix():sha(p)for p in a.sdk_include.rglob('*')if p.is_file()};assert expected==actual,'exact22 pinned genuine SDK closure differs'
    r['inputs']={'original_SHA256':sha(a.original),'compiler_SHA256':sha(a.toolchain/'bin/clang.exe'),'QEMU_SHA256':sha(a.qemu),'SDK_files':actual,'source_freeze_SHA256':sha(ROOT/'SOURCE-FREEZE.json')};dump()
    run('build',[sys.executable,str(F/'tools/build_system_c.py')])
    code="import sys,json;from pathlib import Path;sys.path.insert(0,'firmware-rebuild/tools');from link_c_module import build;from oracle_module_placement import choose_moved_module_address,validate_moved_module_extents;m=json.loads(Path('firmware-rebuild/build/system-linked/C/C-probe.json').read_text());a=choose_moved_module_address(m,needs_application_range=True);q=build(Path('firmware-rebuild/build/frames-moved'),a,Path('firmware-rebuild/profiles/system-c-recovery-9288s.json'),image_link=True);print(json.dumps(validate_moved_module_extents(m,q),indent=2))"
    run('moved',[sys.executable,'-c',code]);run('SDK',[sys.executable,str(F/'tools/verify_gui_frames_sdk.py')]);run('own-stack',[sys.executable,str(F/'tools/audit_c_stack.py')]);run('host-guards',[sys.executable,'-m','unittest','discover','-s',str(F/'tests'),'-p','test_gui_frames_contracts.py','-v'])
    for name,selector,count in [('Frames','native_gui_Draw3DControlFrame',236),('Font-regression','native_gui_TextOutLen',143)]:
        run(name,[sys.executable,str(F/'tools/test_system_c.py'),'--runtime-families-only','--only-function',selector,'--capture-timeouts','--out',str(O/name)])
        check=json.loads((O/name/'runtime-service-family-validation.json').read_text());assert check['result']=='PASS'and check['case_records']==count
    run('independent-pixels',[sys.executable,str(F/'tools/verify_gui_frames_pixels_model.py'),'--cases',str(O/'Frames/test_runtime_gui_frames/exercise/cases.json.gz'),'--out',str(O/'independent-pixel-model.json')])
    build=json.loads((F/'build/system-linked/system-C-build-validation.json').read_text());assert build['C_functions_linked']==1083 and build['output_sha256']=='4396348d6287442aac535ef2f9569176f59db1dcdfa23fa79e265b54384a03c1'
    r.update(result='PASS_FRESH_FRAME_CANDIDATE_BUILD_379_NORMAL_THREE_WAY_NOT_ACCEPTED',kernel_SHA256=build['output_sha256'],Frame_records=236,existing_Font_records=143,ordinary_records=379,original_entries=1083)
except BaseException as error:r.update(result='FAIL_PRESERVED',error=repr(error));dump();raise
else:dump();print(json.dumps(r,indent=2),flush=True)
