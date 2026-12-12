"""Replay this frozen Draw13 source tree from explicit pinned external inputs.

No private analysis directory or already-built object is imported. Run in an
unpacked source archive; output must be a new directory. This front door builds
all current providers, checks actual SDK/ABI and own stacks, then runs exactly
421 Draw-family and 143 existing Font-family normal three-way records.
"""
from pathlib import Path
import argparse,gzip,hashlib,json,os,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
F=ROOT/'firmware-rebuild'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--original',type=Path,required=True)
p.add_argument('--toolchain',type=Path,required=True,help='toolchain root containing bin/clang.exe')
p.add_argument('--qemu',type=Path,required=True)
p.add_argument('--sdk-include',type=Path,required=True,help='exact pinned 22-header genuine Down_Include closure')
p.add_argument('--out',type=Path,required=True,help='new output directory; existing paths are rejected')
a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
env=dict(os.environ);env.update(BBK9288S_SOURCE=str(a.original.resolve()),BBK9288S_TOOLCHAIN=str(a.toolchain.resolve()),BBK9288S_QEMU=str(a.qemu.resolve()),BBK9288S_SDK_INCLUDE=str(a.sdk_include.resolve()))
for key in ['CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','OBJC_INCLUDE_PATH','CLANG_RESOURCE_DIR']:env.pop(key,None)
receipt={'result':'IN_PROGRESS','source_root':str(ROOT),'output':str(out),'steps':[],'whole_system_C_complete':False,'accepted':False,'physical_device':False,'NAND_opened':False}
def dump(): (out/'portable-validation.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8')
def run(name,command):
    log=out/(name+'.log');start=time.time();print('RUN '+name,flush=True)
    with log.open('wb')as stream:r=subprocess.run(command,cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT)
    step={'name':name,'command':command,'exit':r.returncode,'seconds':time.time()-start,'log':str(log),'log_SHA256':sha(log)}
    receipt['steps'].append(step);dump()
    if r.returncode:raise RuntimeError(name+' failed; preserved '+str(log))
    print('PASS '+name,flush=True)
try:
    assert sha(a.original)=='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b','wrong original'
    assert sha(a.toolchain/'bin/clang.exe')=='14b9f8f64aa8f4d5791411fb6806e6496c648bdabbbaf34b8e1d5a6cd5344a6e','wrong compiler'
    freeze=json.loads((ROOT/'SOURCE-FREEZE.json').read_text(encoding='utf8'))
    for name,digest in freeze['files'].items():assert sha(ROOT/name)==digest,'source changed '+name
    expected=json.loads((F/'profiles/draw-text-sdk-headers.json').read_text(encoding='utf8'))['files']
    actual={x.relative_to(a.sdk_include).as_posix():sha(x)for x in a.sdk_include.rglob('*')if x.is_file()}
    assert actual==expected,'not the exact pinned genuine SDK closure'
    receipt['inputs']={'original_SHA256':sha(a.original),'compiler_SHA256':sha(a.toolchain/'bin/clang.exe'),'QEMU_SHA256':sha(a.qemu),'SDK_files':actual,'source_freeze_SHA256':sha(ROOT/'SOURCE-FREEZE.json')};dump()
    run('build',[sys.executable,str(F/'tools/build_system_c.py')])
    code="import sys,json;from pathlib import Path;sys.path.insert(0,'firmware-rebuild/tools');from link_c_module import build;from oracle_module_placement import choose_moved_module_address,validate_moved_module_extents;m=json.loads(Path('firmware-rebuild/build/system-linked/C/C-probe.json').read_text());a=choose_moved_module_address(m,needs_application_range=True);r=build(Path('firmware-rebuild/build/draw-moved'),a,Path('firmware-rebuild/profiles/system-c-recovery-9288s.json'),image_link=True);print(json.dumps(validate_moved_module_extents(m,r),indent=2))"
    run('moved',[sys.executable,'-c',code])
    run('SDK',[sys.executable,str(F/'tools/verify_draw_text_sdk.py')])
    run('own-stack',[sys.executable,str(F/'tools/audit_c_stack.py')])
    for pattern in ['test_typed_font_callbacks.py','test_draw_text_scope.py']:
        run('host-'+pattern[:-3],[sys.executable,'-m','unittest','discover','-s',str(F/'tests'),'-p',pattern,'-v'])
    for name,selector,count in [('Draw13','native_gui_DrawTextEx',421),('Font25-regression','native_gui_TextOutLen',143)]:
        directory=out/name
        run(name,[sys.executable,str(F/'tools/test_system_c.py'),'--runtime-families-only','--only-function',selector,'--capture-timeouts','--out',str(directory)])
        check=json.loads((directory/'runtime-service-family-validation.json').read_text());assert check['result']=='PASS'and check['case_records']==count
    build=json.loads((F/'build/system-linked/system-C-build-validation.json').read_text())
    assert build['result']=='PASS'and build['C_functions_linked']==1073
    assert build['output_sha256']=='8697b915912f7c85575cd715ef6deb32ec798701fd13f9328288dd404056d8d9','archive rebuild image mismatch'
    receipt.update(result='PASS_FRESH_SOURCE_BUILD_564_NORMAL_THREE_WAY_NOT_ACCEPTED',kernel_SHA256=build['output_sha256'],normal_case_records=564,Draw13_normal_case_records=421,existing_Font25_normal_case_records=143,original_functions_linked=1073)
except BaseException as error:
    receipt.update(result='FAIL_PRESERVED',error=repr(error));dump();raise
else:dump();print(json.dumps(receipt,indent=2),flush=True)
