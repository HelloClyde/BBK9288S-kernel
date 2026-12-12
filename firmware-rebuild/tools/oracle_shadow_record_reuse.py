"""Exact C578 post-result record annotation, with three fresh CPU reruns.

The original complete execution and failed unit log remain immutable. Reuse
requires identical firmware, fixtures, oracle bodies, dependencies and actual
newly built linked/moved binaries; only three subject-name fields are added.
"""
from pathlib import Path
import ast,gzip,json,shutil
from oracle_reuse import (archive_manifest,verify_source,dependency_pins,regular,
                          build_identity,sha,read,require)

REFERENCE_ARCHIVE='7d71b115a99448a54fd7c4486b5b14ce0edf62c9dc54d716847a30b5324bcecf'
IMAGE='de1535ccc2e5adeb206cbdf5be1282b8073ecc9836a308f767c319a9f57b9cad'
ADAPTER='firmware-rebuild/tools/test_gui_pixels.py'
MAPPING_ADAPTER='firmware-rebuild/tools/test_runtime_fs_names.py'
CORE='firmware-rebuild/tools/oracle_reuse.py'
ALLOWED={ADAPTER,MAPPING_ADAPTER,CORE,'firmware-rebuild/tools/package_stage4.py',
    'firmware-rebuild/tools/oracle_shadow_record_reuse.py',
    'firmware-rebuild/tests/test_gui_pixel_record_metadata.py',
    'firmware-rebuild/tests/test_oracle_shadow_record_reuse.py'}
OLD_CORE=[('def build_identity(reference,source,proof):','def build_identity(reference,source,proof,expected_cases=CASES):'),
    ("proof['cases']==CASES and proof['C_functions_verified']","proof['cases']==expected_cases and proof['C_functions_verified']"),
    ("'not the original complete 72216-record oracle'","'not the original complete '+str(expected_cases)+'-record oracle'")]
TAG="def _shadow_metadata(result):\n for record in result['cases']:\n  record['function']='native_gui_fb2_DrawPixel'\n"
MAPPING_TAG="def _mapping_metadata(chunks):\n for record in chunks:\n  record['label']='complete-mapping-'+record['function']+'-'+str(record['first'])+'-'+str(record['count'])\n"

def adapter_metadata_only(before,after):
    _metadata_only(before,after,'_shadow_metadata',TAG,'_shadow_metadata(result)')

def mapping_metadata_only(before,after):
    _metadata_only(before,after,'_mapping_metadata',MAPPING_TAG,'_mapping_metadata(chunks)')

def _metadata_only(before,after,helper,tag,call):
    old,new=ast.parse(before),ast.parse(after)
    tags=[n for n in new.body if isinstance(n,ast.FunctionDef)and n.name==helper]
    require(len(tags)==1,'one precise post-result metadata helper required')
    require(ast.dump(tags[0])==ast.dump(ast.parse(tag).body[0]),'metadata helper exceeds record annotation')
    new.body.remove(tags[0]);calls=[]
    for node in ast.walk(new):
        for field,value in ast.iter_fields(node):
            if not isinstance(value,list):continue
            for child in list(value):
                if (isinstance(child,ast.Expr)and isinstance(child.value,ast.Call)
                        and isinstance(child.value.func,ast.Name)and child.value.func.id==helper):
                    calls.append(child);value.remove(child)
    require(len(calls)==1 and ast.dump(calls[0])==ast.dump(ast.parse(call).body[0]),'exactly one metadata call required')
    require(ast.dump(old)==ast.dump(new),'runtime oracle body/input/observer changed')

def compare_manifests(old,new,old_root,new_root):
    changes=[]
    for name in sorted(set(old)|set(new)):
        if old.get(name)==new.get(name):continue
        require(name in ALLOWED and name in new,'changed protected C578 input '+name)
        if name==ADAPTER:
            require(name in old,'old pixel adapter missing')
            adapter_metadata_only((Path(old_root)/name).read_text(encoding='utf-8'),(Path(new_root)/name).read_text(encoding='utf-8'))
        if name==MAPPING_ADAPTER:
            require(name in old,'old mapping adapter missing')
            mapping_metadata_only((Path(old_root)/name).read_text(encoding='utf-8'),(Path(new_root)/name).read_text(encoding='utf-8'))
        if name==CORE:
            before=(Path(old_root)/name).read_text(encoding='utf-8')
            for a,b in OLD_CORE:
                require(before.count(a)==1,'identity guard original differs');before=before.replace(a,b)
            require(before==(Path(new_root)/name).read_text(encoding='utf-8'),'identity guard changes exceed expected-count parameter')
        changes.append({'path':name,'old':old.get(name),'new':new[name]})
    require(any(r['path']==ADAPTER for r in changes),'missing record metadata repair')
    return changes

def prepare_reuse(reference,old_archive,new_archive,source,config):
    reference,source=Path(reference).resolve(),Path(source).resolve()
    require(reference!=source and not source.is_relative_to(reference)and not reference.is_relative_to(source),'source directories overlap')
    require(sha(old_archive)==REFERENCE_ARCHIVE,'not the sealed original executed C578 archive')
    old,new=archive_manifest(old_archive),archive_manifest(new_archive)
    verify_source(reference,old);verify_source(source,new)
    changes=compare_manifests(old,new,reference,source);pins=dependency_pins(reference,source,config)
    proof=read(reference/'firmware-rebuild/build/system-c-validation/system-C-differential-validation.json')
    require(proof['result']=='PASS'and proof['C_kernel_sha256']==IMAGE and proof['C_functions_verified']==578
        and proof['cases']==81293 and proof['logical_function_calls']==212613
        and proof['intentional_input_observations_excluded_from_equality_cases']==106,'wrong original C578 proof')
    require(not(reference/'firmware-rebuild/build/system-c-validation/oracle-reuse-validation.json').exists(),'reuse chains forbidden')
    return {'reference_source_root':str(reference),'fresh_source_root':str(source),'reference_archive':str(Path(old_archive).resolve()),
        'reference_archive_sha256':sha(old_archive),'new_archive':str(Path(new_archive).resolve()),'new_archive_sha256':sha(new_archive),
        'old_manifest':old,'new_manifest':new,'allowed_changes':changes,'allowed_change_policy':sorted(ALLOWED),'dependency_inputs':pins}

def annotated_records(rows):
    require(len(rows)==3,'expected exactly three shadow records')
    return [{**row,'function':'native_gui_fb2_DrawPixel'}for row in rows]

def annotated_mapping_records(rows):
    require(len(rows)==32,'expected exactly 32 complete mapping records')
    require({r['function']for r in rows}=={'native_fs_oem_to_ucs','native_fs_ucs_to_oem'},'wrong mapping subjects')
    require(all(r['count']==4096 for r in rows),'mapping batch sizes changed')
    return [{**r,'label':'complete-mapping-'+r['function']+'-'+str(r['first'])+'-'+str(r['count'])}for r in rows]

def reuse_oracle(context,source,config):
    from test_system_c import OracleGuest
    from oracle_provider_aliases import expand_provider_aliases
    from test_gui_pixels import exercise_shadow_alias
    from test_runtime_fs_names import exercise_complete_mapping
    reference=Path(context['reference_source_root']);source=Path(source).resolve()
    require(str(source)==context['fresh_source_root'],'fresh source changed')
    require(sha(context['reference_archive'])==REFERENCE_ARCHIVE and sha(context['new_archive'])==context['new_archive_sha256'],'archive changed')
    verify_source(reference,context['old_manifest']);verify_source(source,context['new_manifest'])
    pins=dependency_pins(reference,source,config,True);require(pins==context['dependency_inputs'],'dependency changed')
    old=reference/'firmware-rebuild/build/system-c-validation';dest=source/'firmware-rebuild/build/system-c-validation'
    require(dest.is_dir()and {p.name for p in dest.iterdir()}=={'moved'},'fresh output must contain only its newly compiled moved module')
    proof=read(old/'system-C-differential-validation.json');identity=build_identity(reference,source,proof,81293)
    require(identity['kernel_sha256']==IMAGE and proof['source_sha256']==pins['original_source_sha256'],'wrong image/source')
    previous=json.load(gzip.open(old/'test_gui_pixels/exercise_shadow_alias/cases.json.gz','rt',encoding='utf-8'))
    expected=annotated_records(previous);spec=read(source/'firmware-rebuild/profiles/system-c-recovery-9288s.json')
    previous_mapping=json.load(gzip.open(old/'test_runtime_fs_names/exercise_complete_mapping/cases.json.gz','rt',encoding='utf-8'))
    expected_mapping=annotated_mapping_records(previous_mapping)
    built=source/'firmware-rebuild/build/system-linked';km=read(built/'kernel-system-C.json');moved=read(dest/'moved/C-probe.json')
    lookup=[{f['name']:int(f['start'],16)for f in spec['functions']},
        {n:int(v,16)for n,v in km['symbols'].items()},{n:int(v,16)for n,v in moved['symbols'].items()}]
    lookup=[expand_provider_aliases(spec,row)for row in lookup];guests=[];rerun=dest/'shadow-record-rerun';rerun.mkdir()
    try:
        for i,label in enumerate(['factory','actual-linked-C','actual-moved-C']):
            guest=OracleGuest(built/'kernel-system-C.bin'if i==1 else config.SOURCE,rerun,label);guests.append(guest)
            if i==2:guest.remote.write(int(moved['address'],16),(dest/'moved/C-probe.bin').read_bytes())
        result=exercise_shadow_alias(guests,lookup,rerun)
        require(result['cases']==expected and result['case_count']==result['function_calls']==3,'fresh shadow runtime records/digests differ')
        require(result['per_function']=={'native_gui_fb2_DrawPixel':3},'shadow call accounting changed')
        mapping=exercise_complete_mapping(guests,lookup,rerun/'complete-mapping')
        require(mapping['cases']==expected_mapping and mapping['case_count']==32 and mapping['function_calls']==131072,'fresh mapping runtime records/digests differ')
        require(mapping['per_function']=={'native_fs_oem_to_ucs':65536,'native_fs_ucs_to_oem':65536},'mapping call accounting changed')
    finally:
        for guest in guests:guest.close()
    copied={}
    for path in old.rglob('*'):
        if not path.is_file()or path.relative_to(old).parts[0]=='moved':continue
        regular(path,old);relative=path.relative_to(old);target=dest/relative;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(path,target);require(sha(target)==sha(path),'copied proof differs')
        copied[relative.as_posix()]={'sha256':sha(target),'bytes':target.stat().st_size}
    with gzip.open(dest/'test_gui_pixels/exercise_shadow_alias/cases.json.gz','wt',encoding='utf-8')as f:json.dump(expected,f)
    with gzip.open(dest/'test_runtime_fs_names/exercise_complete_mapping/cases.json.gz','wt',encoding='utf-8')as f:json.dump(expected_mapping,f)
    rows=json.load(gzip.open(old/'gui-cases.json.gz','rt',encoding='utf-8'));changed=0;mapping_changed=0
    for row in rows:
        if row.get('GUI_family')=='GUI_pixels'and row.get('exercise')=='exercise_shadow_alias':
            original={k:v for k,v in row.items()if k not in ['GUI_family','exercise']}
            require(original==previous[changed],'combined shadow record differs from family record')
            row['function']='native_gui_fb2_DrawPixel';changed+=1
        if row.get('runtime_family')=='FS_names'and row.get('exercise')=='exercise_complete_mapping':
            original={k:v for k,v in row.items()if k not in ['runtime_family','exercise']}
            require(original==previous_mapping[mapping_changed],'combined mapping record differs')
            row['label']=expected_mapping[mapping_changed]['label'];mapping_changed+=1
    require(changed==3 and mapping_changed==32 and all('function'in row and'label'in row for row in rows),'combined record schema or subject count differs')
    with gzip.open(dest/'gui-cases.json.gz','wt',encoding='utf-8')as f:json.dump(rows,f)
    report={'result':'PASS_STRICT_C578_SHADOW_RECORD_METADATA_REUSE','full_oracle_executed_in_this_fresh_directory':False,
        'reference_source_root_containing_original_executed_evidence':str(reference),'fresh_rebuilt_source_root':str(source),
        'reference_source_archive_sha256':REFERENCE_ARCHIVE,'new_source_archive_sha256':context['new_archive_sha256'],
        'allowed_changes':context['allowed_changes'],'allowed_change_policy':context['allowed_change_policy'],'dependency_inputs':pins,
        'fresh_kernel_linked_and_newly_built_moved_identity':identity,'reused_full_oracle_records':81293,
        'original_fullproof_sha256':sha(old/'system-C-differential-validation.json'),'copied_fullproof_sha256':sha(dest/'system-C-differential-validation.json'),
        'copied_original_evidence_before_record_annotation':copied,'only_changed_record_fields':[{'count':3,'field':'function','value':'native_gui_fb2_DrawPixel'},{'count':32,'field':'label','value':'subject/first/count-derived mapping label'}],
        'reexecuted_shadow_cases':3,'reexecuted_records_excluding_added_function_and_all_digests_identical':True,
        'reexecuted_mapping_records':32,'reexecuted_mapping_actual_C_calls_per_guest':131072,
        'reexecuted_mapping_records_excluding_added_label_and_all_digests_identical':True,
        'new_moved_module_retained_not_replaced_by_old_build_files':True,'independent_fresh_checks_required_before_package_promotion':True,
        'scope':'Original full C578 execution retained; final archive independently compiled; three shadow cases and all 32 mapping batches reexecuted. Only record names/labels added. No full-oracle reexecution claim.'}
    (dest/'oracle-reuse-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return report
