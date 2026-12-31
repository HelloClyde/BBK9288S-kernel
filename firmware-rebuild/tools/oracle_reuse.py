"""Narrow C444 oracle evidence reuse; firmware/oracle inputs never change."""
import source_tree
from pathlib import Path,PurePosixPath
import hashlib,json,shutil,stat,zipfile

CASES=72216
COORDINATOR='firmware-rebuild/tools/package_stage4.py'
HELPER='firmware-rebuild/tools/oracle_reuse.py'
UNIT='firmware-rebuild/tests/test_system_link.py'
REUSE_UNIT='firmware-rebuild/tests/test_oracle_reuse.py'
DOC='firmware-rebuild/SYSTEM_RECOVERY.md'
ALLOWED={COORDINATOR,HELPER,UNIT,REUSE_UNIT,DOC}
OLD_ASSERT="        self.assertEqual(set(proof['void_return_entries']),set(reference['recovered_void_entries']))"
NEW_ASSERT="        self.assertEqual(set(proof['void_return_entries']),{f['name']for f in self.spec['functions']if f['return']=='void'})"

def sha(path):
    with Path(path).open('rb')as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def require(value,reason):
    if not value:raise ValueError('oracle reuse rejected: '+reason)
def member_name(name):
    path=PurePosixPath(name)
    require(name.startswith('source/')and '\\'not in name and ':'not in name and '\0'not in name
        and all(p not in ('','.','..')for p in path.parts)and name==path.as_posix(),'unsafe ZIP member '+repr(name))
    return path.relative_to('source').as_posix()
def archive_manifest(path):
    result={};folded=set()
    with zipfile.ZipFile(path)as archive:
        require(archive.testzip()is None,'corrupt source ZIP')
        for info in archive.infolist():
            require(not info.is_dir()and not stat.S_ISLNK(info.external_attr>>16),'non-file ZIP member')
            require(info.orig_filename==info.filename,'noncanonical raw ZIP member '+repr(info.orig_filename))
            name=member_name(info.filename)
            require(name.casefold()not in folded,'duplicate/case-colliding ZIP member '+name);folded.add(name.casefold())
            with archive.open(info)as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
            result[name]={'sha256':digest,'bytes':info.file_size}
    require(result,'empty source ZIP');return result
def regular(path,root):
    path=Path(path);root=Path(root).resolve()
    require(path.resolve().is_relative_to(root)and path.is_file(),'missing/escaped file '+str(path))
    current=path
    while current!=root:
        state=current.stat();require(not current.is_symlink()and not(getattr(state,'st_file_attributes',0)&0x400),'symlink/reparse file '+str(path))
        current=current.parent
def verify_source(root,manifest):
    root=Path(root).resolve()
    for name,item in manifest.items():
        path=root/name;regular(path,root)
        require(path.stat().st_size==item['bytes']and sha(path)==item['sha256'],'ZIP member differs from source '+name)
    # Reject unarchived executable/input files that could shadow the oracle.
    for folder in ['firmware-rebuild/src','firmware-rebuild/profiles','firmware-rebuild/tools','firmware-rebuild/tests/fixtures','firmware-rebuild/tools']:
        for path in (root/folder).rglob('*'):
            if path.is_file()and'__pycache__'not in path.parts:
                require(path.relative_to(root).as_posix()in manifest,'unarchived protected input '+str(path))
def compare_manifests(old,new,old_root,new_root):
    changes=[]
    for name in sorted(set(old)|set(new)):
        if old.get(name)==new.get(name):continue
        require(name in ALLOWED and name in new,'changed protected firmware/oracle/dependency input '+name)
        if name==UNIT:
            require(name in old,'unit contract file cannot be newly invented')
            before=(Path(old_root)/name).read_text(encoding='utf-8');after=(Path(new_root)/name).read_text(encoding='utf-8')
            require(before.count(OLD_ASSERT)==1 and after==before.replace(OLD_ASSERT,NEW_ASSERT),'unit changes exceed exact void-set assertion fix')
        changes.append({'path':name,'old':old.get(name),'new':new[name]})
    return changes
def actual_tools(source,config):
    paths={'qemu':config.QEMU,'clang':config.TOOLCHAIN/'clang.exe','objcopy':config.TOOLCHAIN/'llvm-objcopy.exe',
        'readelf':config.TOOLCHAIN/'llvm-readelf.exe','recipe':Path(source)/'firmware-rebuild/tools/c33_assembly.py',
        'decoder_recipe':Path(source)/'firmware-rebuild/tools/qmp_disasm.py'}
    return {name:sha(path)for name,path in paths.items()}
def dependency_pins(reference,source,config,new_build=False):
    reference,source=Path(reference),Path(source)
    old=read(reference/'firmware-rebuild/build/baseline/opcode-validation.json')
    old_native=read(reference/'firmware-rebuild/build/system-linked/native/opcode-validation.json')
    require(old['all_65536_encodings_byte_exact']and old_native['all_65536_encodings_byte_exact'],'old opcode proof incomplete')
    require(old['tools']==old_native['tools']==actual_tools(source,config),'actual tool/decoder pins changed')
    baseline=read(reference/'firmware-rebuild/build/baseline/rebuild-validation.json')
    require(baseline['result']=='PASS'and baseline['byte_identical']and baseline['input_sha256']==baseline['output_sha256']==sha(config.SOURCE),'original dependency input changed')
    if new_build:
        for folder in ['baseline','system-linked/native']:
            current=read(source/'firmware-rebuild/build'/folder/'opcode-validation.json')
            require(current['all_65536_encodings_byte_exact']and current['tools']==old['tools'],'fresh opcode pins differ '+folder)
        rebuilt=read(source/'firmware-rebuild/build/baseline/rebuild-validation.json')
        require(rebuilt['result']=='PASS'and rebuilt['byte_identical']and rebuilt['input_sha256']==rebuilt['output_sha256']==baseline['input_sha256'],'fresh native baseline input differs')
    return {'original_source_sha256':sha(config.SOURCE),'recorded_and_actual_tool_pins':old['tools'],
        'dependencies_lock_sha256':sha(source/'dependencies.lock.json')}
def prepare_reuse(reference,old_archive,new_archive,source,config):
    reference,source=Path(reference).resolve(),Path(source).resolve()
    require(reference!=source and not source.is_relative_to(reference)and not reference.is_relative_to(source),'reference/fresh source overlap')
    old,new=archive_manifest(old_archive),archive_manifest(new_archive)
    verify_source(reference,old);verify_source(source,new)
    changes=compare_manifests(old,new,reference,source)
    pins=dependency_pins(reference,source,config)
    require(not(reference/'firmware-rebuild/build/system-c-validation/oracle-reuse-validation.json').exists(),'reference must be original executed evidence, not a reuse chain')
    return {'reference_source_root':str(reference),'fresh_source_root':str(source),'reference_archive':str(Path(old_archive).resolve()),
        'reference_archive_sha256':sha(old_archive),'new_archive':str(Path(new_archive).resolve()),'new_archive_sha256':sha(new_archive),
        'allowed_change_policy':sorted(ALLOWED),'allowed_changes':changes,'old_manifest':old,'new_manifest':new,'dependency_inputs':pins}
def equal_binary(old,new):
    require(Path(old).stat().st_size==Path(new).stat().st_size,'binary size differs '+str(new))
    with Path(old).open('rb')as a,Path(new).open('rb')as b:
        while True:
            x,y=a.read(1024*1024),b.read(1024*1024)
            require(x==y,'binary bytes differ '+str(new))
            if not x:break
    return sha(new)
def build_identity(reference,source,proof,expected_cases=CASES):
    old=Path(reference)/'firmware-rebuild/build/system-linked';new=Path(source)/'firmware-rebuild/build/system-linked'
    a,b=read(old/'system-C-build-validation.json'),read(new/'system-C-build-validation.json')
    require(a['result']==b['result']=='PASS','build receipt not PASS')
    keys={'C_kernel_sha256':'output_sha256','profile_sha256':'C_profile_sha256','C_sources_sha256':'C_sources_sha256',
        'C_headers_sha256':'C_headers_sha256','C_data_sources_sha256':'C_data_sources_sha256'}
    for pk,bk in keys.items():require(proof[pk]==a[bk]==b[bk],'fullproof/build input hash mismatch '+pk)
    profile=Path(source)/'firmware-rebuild/profiles/system-c-recovery-9288s.json';spec=read(profile)
    require(sha(profile)==b['C_profile_sha256'],'actual fresh profile changed')
    tree=source_tree.SourceTree(Path(source)/'firmware-rebuild/src')
    for key in ['C_sources_sha256','C_headers_sha256','C_data_sources_sha256']:
        for name,digest in b[key].items():
            path=tree.file(name);regular(path,source)
            require(sha(path)==digest,'actual C/header/data changed '+name)
    require(proof['result']=='PASS'and proof['cases']==expected_cases and proof['C_functions_verified']==len(spec['functions'])
        and set(proof['per_function'])=={f['name']for f in spec['functions']}
        and proof['original_linked_and_moved_C_equal']and proof['callee_saved_registers_and_SP_preserved'],'not the original complete '+str(expected_cases)+'-record oracle')
    kernel=equal_binary(old/'kernel-system-C.bin',new/'kernel-system-C.bin')
    require(kernel==a['output_sha256'],'kernel receipt hash differs')
    km_old,km_new=read(old/'kernel-system-C.json'),read(new/'kernel-system-C.json')
    require(km_old==km_new and km_new['output_sha256']==kernel,'kernel symbol mapping differs')
    compared={}
    for label,previous,current in [('linked',old/'C',new/'C'),
            ('moved',Path(reference)/'firmware-rebuild/build/system-c-validation/moved',Path(source)/'firmware-rebuild/build/system-c-validation/moved')]:
        digest=equal_binary(previous/'C-probe.bin',current/'C-probe.bin');x,y=read(previous/'C-probe.json'),read(current/'C-probe.json')
        require(x==y and y['result']=='PASS'and y['sha256']==digest and y['profile_sha256']==b['C_profile_sha256']
            and y['bytes']==(current/'C-probe.bin').stat().st_size,'actual '+label+' C module/symbol metadata differs')
        start=int(y['address'],16);require(start==(0x2396000 if label=='linked'else 0x2700000),'wrong '+label+' C placement')
        require(all(start<=int(at,16)<start+y['bytes']for ns in ['symbols','C_bodies','CPU_labels']for at in y[ns].values()),'C symbol points outside actual module')
        if label=='linked':
            for namespace in ['symbols','C_bodies','CPU_labels']:
                require(all(km_new['symbols'].get(name)==at for name,at in y[namespace].items()),'linked '+namespace+' differs from kernel mapping')
        compared[label]={'sha256':digest,'bytes':y['bytes'],'address':y['address'],
            'symbols_and_CPU_maps_sha256':hashlib.sha256(json.dumps({k:y[k]for k in ['symbols','C_bodies','CPU_labels']},sort_keys=True).encode()).hexdigest()}
    return {'kernel_sha256':kernel,'C_profile_sha256':b['C_profile_sha256'],'modules':compared,'all_required_build_hash_maps_equal':True}
def reuse_oracle(context,source,config):
    reference=Path(context['reference_source_root']);source=Path(source)
    require(source.resolve()==Path(context['fresh_source_root']),'fresh directory changed')
    require(sha(context['reference_archive'])==context['reference_archive_sha256']and sha(context['new_archive'])==context['new_archive_sha256'],'archive changed during rebuild')
    verify_source(reference,context['old_manifest']);verify_source(source,context['new_manifest'])
    pins=dependency_pins(reference,source,config,new_build=True)
    require(pins==context['dependency_inputs'],'dependency changed during rebuild')
    old=reference/'firmware-rebuild/build/system-c-validation';dest=source/'firmware-rebuild/build/system-c-validation'
    require(dest.is_dir()and {p.name for p in dest.iterdir()}=={'moved'},'fresh validation must contain only its newly built moved module')
    proof=read(old/'system-C-differential-validation.json');identity=build_identity(reference,source,proof)
    require(proof['source_sha256']==pins['original_source_sha256'],'full oracle original input differs')
    copied={}
    for path in old.rglob('*'):
        if not path.is_file()or path.relative_to(old).parts[0]=='moved':continue
        regular(path,old);relative=path.relative_to(old);target=dest/relative
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,target)
        require(sha(target)==sha(path),'copied oracle evidence differs '+str(relative))
        copied[relative.as_posix()]={'sha256':sha(target),'bytes':target.stat().st_size}
    report={'result':'PASS_STRICT_IDENTICAL_INPUT_ORACLE_EVIDENCE_REUSE','full_oracle_executed_in_this_fresh_directory':False,
        'reference_source_root_containing_original_executed_evidence':str(reference),'fresh_rebuilt_source_root':str(source),
        'reference_source_archive_sha256':context['reference_archive_sha256'],'new_source_archive_sha256':context['new_archive_sha256'],
        'allowed_changes':context['allowed_changes'],'allowed_change_policy':context['allowed_change_policy'],'dependency_inputs':pins,
        'fresh_kernel_linked_and_newly_built_moved_identity':identity,'reused_full_oracle_records':CASES,
        'original_fullproof_sha256':sha(old/'system-C-differential-validation.json'),'copied_fullproof_sha256':sha(dest/'system-C-differential-validation.json'),
        'copied_evidence_files':copied,'new_moved_module_retained_not_replaced_by_old_build_files':True,
        'independent_fresh_checks_required_before_package_promotion':True,
        'oracle_execution_in_reference_copy_claimed':False,
        'scope':'Only original 72216-record oracle evidence is reused. The coordinator still requires native/direct-C baselines, fresh kernel/linked/moved builds, boot/core/stack/arithmetic/rotate/inventory and unittest in the new directory before package promotion. No claim of oracle re-execution.'}
    (dest/'oracle-reuse-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return report
