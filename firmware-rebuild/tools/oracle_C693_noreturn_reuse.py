"""Reuse one completed C693 oracle after an exact host-unit contract fix."""
from pathlib import Path
import json,shutil
from oracle_reuse import (sha,read,require,archive_manifest,verify_source,dependency_pins,
    build_identity,regular)

OLD_ARCHIVE='6d45a3f6dc782f5e93cf2a733f41adaefa11cdb7519afbd8e32948b8a0a7bd2d'
KERNEL='21c4cdef84cb1d97c098956d0d32ddd1037523f39de8d2f77f57f6204644776d'
PROFILE='4036f6c17a612956e9a745df6f8353a5ec03c3113f008b84e35ca28a3511a846'
CASES=86133
UNIT='firmware-rebuild/tests/test_system_link.py'
COORDINATOR='firmware-rebuild/tools/package_stage4.py'
HELPER='firmware-rebuild/tools/oracle_C693_noreturn_reuse.py'
REUSE_UNIT='firmware-rebuild/tests/test_oracle_C693_noreturn_reuse.py'
ALLOWED={UNIT,COORDINATOR,HELPER,REUSE_UNIT}
OLD_ASSERT="        self.assertTrue(all(f['balanced_exit_paths']>0 for f in rows.values()))"
NEW_ASSERT="""        verified=r['explicit_C_noreturn_contracts']
        self.assertEqual(set(verified),{f['name']for f in self.spec['functions']if f.get('noreturn')})
        self.assertTrue(all(v['actual_C_NoReturn_attribute']for v in verified.values()))
        for name,row in rows.items():
            if name in verified:
                self.assertEqual(row['balanced_exit_paths'],0,name)
                self.assertFalse(row['returning_ABI_for_nonreturning_paths_claimed'])
                self.assertTrue(row['closed_nonreturning_loop_states']or row['explicit_nonreturning_terminals'],name)
            else:self.assertGreater(row['balanced_exit_paths'],0,name)"""
OLD_ROUTE="""        if args.reuse_shadow_record_metadata:
            from oracle_shadow_record_reuse import prepare_reuse,reuse_oracle
        else:
            from oracle_reuse import prepare_reuse,reuse_oracle"""
NEW_ROUTE=OLD_ROUTE.replace('        else:',"        elif function_count==693:\n            from oracle_C693_noreturn_reuse import prepare_reuse,reuse_oracle\n        else:")

def unit_fix_only(before,after):
    require(before.count(OLD_ASSERT)==1 and after==before.replace(OLD_ASSERT,NEW_ASSERT),
        'unit change exceeds exact returning/nonreturning frame contract fix')

def coordinator_route_only(before,after):
    require(before.count(OLD_ROUTE)==1 and after==before.replace(OLD_ROUTE,NEW_ROUTE),
        'coordinator change exceeds the exact C693 reuse-helper selection')

def compare_manifests(old,new,old_root,new_root):
    changes=[]
    for name in sorted(set(old)|set(new)):
        if old.get(name)==new.get(name):continue
        require(name in ALLOWED and name in new,'changed protected firmware/oracle/dependency input '+name)
        if name==UNIT:
            require(name in old,'existing unit file required')
            unit_fix_only((Path(old_root)/name).read_text(encoding='utf-8'),(Path(new_root)/name).read_text(encoding='utf-8'))
        elif name==COORDINATOR:
            require(name in old,'existing coordinator required')
            coordinator_route_only((Path(old_root)/name).read_text(encoding='utf-8'),(Path(new_root)/name).read_text(encoding='utf-8'))
        changes.append({'path':name,'old':old.get(name),'new':new[name]})
    require(any(row['path']==UNIT for row in changes),'exact unit fix must be present')
    return changes

def prepare_reuse(reference,old_archive,new_archive,source,config):
    reference,source=Path(reference).resolve(),Path(source).resolve()
    require(reference!=source and not reference.is_relative_to(source)and not source.is_relative_to(reference),'reference/fresh overlap')
    require(sha(old_archive)==OLD_ARCHIVE,'unrecognized executed C693 source archive')
    old,new=archive_manifest(old_archive),archive_manifest(new_archive)
    verify_source(reference,old);verify_source(source,new)
    changes=compare_manifests(old,new,reference,source);pins=dependency_pins(reference,source,config)
    proof=read(reference/'firmware-rebuild/build/system-c-validation/system-C-differential-validation.json')
    require(proof['result']=='PASS'and proof['C_kernel_sha256']==KERNEL and proof['profile_sha256']==PROFILE
        and proof['C_functions_verified']==693 and proof['cases']==CASES and proof['logical_function_calls']==217456
        and all(count>0 for count in proof['per_function'].values()),'reference is not the complete executed C693 oracle')
    require(not(reference/'firmware-rebuild/build/system-c-validation/oracle-reuse-validation.json').exists(),'reuse chains forbidden')
    return {'reference_source_root':str(reference),'fresh_source_root':str(source),'reference_archive':str(Path(old_archive).resolve()),
        'reference_archive_sha256':sha(old_archive),'new_archive':str(Path(new_archive).resolve()),'new_archive_sha256':sha(new_archive),
        'allowed_change_policy':sorted(ALLOWED),'allowed_changes':changes,'old_manifest':old,'new_manifest':new,'dependency_inputs':pins}

def reuse_oracle(context,source,config):
    reference=Path(context['reference_source_root']);source=Path(source)
    require(source.resolve()==Path(context['fresh_source_root']),'fresh root changed')
    require(sha(context['reference_archive'])==context['reference_archive_sha256']and sha(context['new_archive'])==context['new_archive_sha256'],'source archive changed')
    verify_source(reference,context['old_manifest']);verify_source(source,context['new_manifest'])
    pins=dependency_pins(reference,source,config,new_build=True);require(pins==context['dependency_inputs'],'tools/dependency pins changed')
    previous=reference/'firmware-rebuild/build/system-c-validation';dest=source/'firmware-rebuild/build/system-c-validation'
    require(dest.is_dir()and {p.name for p in dest.iterdir()}=={'moved'},'fresh moved-only directory required')
    proof=read(previous/'system-C-differential-validation.json');identity=build_identity(reference,source,proof,expected_cases=CASES)
    require(proof['source_sha256']==pins['original_source_sha256'],'native oracle input changed')
    copied={}
    for path in previous.rglob('*'):
        if not path.is_file()or path.relative_to(previous).parts[0]=='moved':continue
        regular(path,previous);relative=path.relative_to(previous);target=dest/relative
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,target)
        require(sha(target)==sha(path),'oracle evidence copy mismatch '+str(relative))
        copied[relative.as_posix()]={'sha256':sha(target),'bytes':target.stat().st_size}
    report={'result':'PASS_STRICT_IDENTICAL_C693_INPUT_ORACLE_EVIDENCE_REUSE','full_oracle_executed_in_this_fresh_directory':False,
        'reference_source_root_containing_original_executed_evidence':str(reference),'fresh_rebuilt_source_root':str(source),
        'reference_source_archive_sha256':context['reference_archive_sha256'],'new_source_archive_sha256':context['new_archive_sha256'],
        'allowed_changes':context['allowed_changes'],'allowed_change_policy':context['allowed_change_policy'],'dependency_inputs':pins,
        'fresh_kernel_linked_and_newly_built_moved_identity':identity,'reused_full_oracle_records':CASES,
        'reused_subject_calls':217456,'original_fullproof_sha256':sha(previous/'system-C-differential-validation.json'),
        'copied_fullproof_sha256':sha(dest/'system-C-differential-validation.json'),'copied_evidence_files':copied,
        'new_moved_module_retained_not_replaced_by_old_build_files':True,'oracle_execution_in_reference_copy_claimed':False,
        'independent_fresh_checks_required_before_package_promotion':True,
        'scope':'Only the exact host unit fix distinguishes returning entries from actual C NoReturn loops. All firmware, profiles, headers, data, oracle exercises, input assets and dependencies are byte-identical. Rebuild, boot/core/stack/arithmetic/rotate/inventory and all units run fresh; the complete 86133-record execution remains the original immutable source directory.'}
    (dest/'oracle-reuse-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');return report
