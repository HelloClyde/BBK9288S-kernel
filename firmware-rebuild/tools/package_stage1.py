"""Local development bundle plus a fresh, Git-free source-archive rebuild."""
import source_tree
from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
import config

def sha(path):
    with Path(path).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    base=ROOT/'firmware-rebuild/build';built=base/'baseline'
    report=json.loads((built/'rebuild-validation.json').read_text())
    assert report['byte_identical']and report['input_sha256']==sha(config.SOURCE)
    assert sha(built/'kernel-9288s-native-rebuilt.bin')==report['input_sha256']
    # Local workspace output; no publication or device access.
    local=ROOT.parents[1]/'local/9288S-Rebuild-stage1';local.mkdir(parents=True,exist_ok=True)
    source_files={}
    for path in (ROOT/'firmware-rebuild').rglob('*'):
        rel=path.relative_to(ROOT)
        if path.is_file()and 'build'not in rel.parts and '__pycache__'not in rel.parts:
            source_files[rel.as_posix()]=path
    # Decoder/CPU/boot transport helpers share the already-tested local harness.
    for path in (ROOT/'firmware-rebuild/tools').glob('*.py'):
        source_files[path.relative_to(ROOT).as_posix()]=path
    for name in ('tools/firmware_version.py','dependencies.lock.json','VERSION','LICENSE'):
        source_files[name]=ROOT/name
    source_zip=local/'BBK9288S-rebuild-stage1-source.zip'
    with zipfile.ZipFile(source_zip,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
        for name,path in sorted(source_files.items()):
            info=zipfile.ZipInfo('source/'+name,(2026,12,9,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,path.read_bytes(),compresslevel=9)
    verify=Path(tempfile.mkdtemp(prefix='source-archive-rebuild-',dir=base))
    with zipfile.ZipFile(source_zip)as z:
        assert z.testzip()is None
        for name in z.namelist():
            target=(verify/name).resolve();assert target.is_relative_to(verify.resolve());z.extract(name,verify)
    env=os.environ.copy()
    for key in ('GITHUB_REF','GITHUB_REF_TYPE','GITHUB_REF_NAME'):env.pop(key,None)
    env.update(BBK9288S_SOURCE=str(config.SOURCE.resolve()),
        BBK9288S_TOOLCHAIN=str(config.TOOLCHAIN.parent.resolve()),BBK9288S_QEMU=str(config.QEMU.resolve()))
    source=verify/'source';assert not(source/'.git').exists()
    subprocess.run([sys.executable,'firmware-rebuild/tools/rebuild_native.py'],cwd=source,env=env,check=True)
    fresh=source/'firmware-rebuild/build/baseline'
    assert sha(fresh/'kernel-9288s-native-rebuilt.bin')==report['input_sha256']
    subprocess.run([sys.executable,'-m','unittest','discover','-s','firmware-rebuild/tests','-v'],
        cwd=source,env=env,check=True)
    reports=local/'reports';reports.mkdir(exist_ok=True)
    generated=local/'generated';generated.mkdir(exist_ok=True)
    for name in ('prelude.s','instructions.s','instructions.lst','data.s','native_registry.c',
                 'native.ld','native.map','native.elf','original-body.bin'):
        shutil.copy2(built/name,generated/name)
    shutil.copy2(source_tree.sources(ROOT/'firmware-rebuild/src').file('native_registry.h'),generated/'native_registry.h')
    shutil.copy2(built/'kernel-9288s-native-rebuilt.bin',local/'ORIGINAL-EQUIVALENT-BASELINE.bin')
    for name in ('rebuild-validation.json','opcode-validation.json'):
        shutil.copy2(built/name,reports/name)
    shutil.copy2(base/'relocation-audit/relocation-validation.json',reports/'relocation-validation.json')
    routes=[]
    for case in [str(i)for i in range(6)]+['time-caption']:
        folder=base/('runtime-time-caption-retry1'if case=='time-caption'else'runtime-'+case)
        route=json.loads((folder/'native-runtime-validation.json').read_text(encoding='utf-8'))
        assert route['kernel_sha256']==report['input_sha256']and route['entry_resolved_by_native_GUI']
        assert not route['function_entry_injected']and route['touch_entry']==route['expected_entry']
        if case in ('3','time-caption'):
            assert route['time_window_proc']=='0x0206aca8'and route['time_window_closed_without_confirming_edits']
        routes.append(route)
        shutil.copy2(folder/'native-runtime-validation.json',reports/('runtime-'+case+'.json'))
        if case in ('3','time-caption'):
            shutil.copy2(folder/'original-time-setup.png',local/('time-setup-'+case+'.png'))
    shutil.copy2(base/'runtime-3/original-tools.png',local/'original-tools.png')
    fail=base/'runtime-time-caption.log'
    if fail.exists():shutil.copy2(fail,reports/'first-time-caption-startup-failure.txt')
    result={'result':'PASS','kernel_sha256':report['input_sha256'],
        'source_archive_sha256':sha(source_zip),'fresh_archive_rebuild_byte_identical':True,
        'git_or_GitHub_environment_required':False,'private_pinned_inputs_required':True,
        'unit_tests':13,'native_GUI_routes':len(routes),'time_windows_opened_and_closed':2,
        'full_application_execution_for_other_tools':False,
        'startup_observation':'first caption guest did not reach home before Tools; fresh guest passed; failure log retained',
        'new_feature_migration_complete':False,'physical_device':False}
    (reports/'stage1-validation.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    shutil.copy2(ROOT/'firmware-rebuild/README.md',local/'README.md')
    shutil.copy2(ROOT/'LICENSE',local/'LICENSE')
    assert sha(ROOT.parents[1]/'nand-user.raw')=='799b51c12192d1fabf56f0a856d20d488f0399dcce0095e3bbe635dc101498c0'
    files=sorted(p for p in local.rglob('*')if p.is_file()and p.name!='SHA256SUMS.txt')
    (local/'SHA256SUMS.txt').write_text(''.join(f'{sha(path)}  {path.relative_to(local).as_posix()}\n'for path in files),encoding='utf-8',newline='\n')
    print(json.dumps({'local_package':str(local),'files':len(files),'source_zip_sha256':sha(source_zip),
        'kernel_sha256':report['input_sha256']},indent=2))

if __name__=='__main__':main()
