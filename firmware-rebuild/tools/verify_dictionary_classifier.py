"""Classify-only provenance/type rejection gate. No VM is started by this tool."""
from legacy_sources import flat_sources
from pathlib import Path
import argparse,copy,gzip,json,shutil,subprocess
from typed_dictionary_classifier import (TABLE,CONSUMER,validated_classify_slots,
    validate_classify_C_types,split_classify_data_source,classify_layout)
from typed_dictionary_methods import split_dictionary_data_source,dictionary_layout

def verify_classify_contracts(spec,body,base,memory,source_root,out,native=None):
    slots=validated_classify_slots(body,base,spec,memory)
    if not slots:return dict(result='NO_CLASSIFY_PROVIDERS_OR_SELECTION_UNCHANGED',methods=0)
    out=Path(out);out.mkdir(parents=True,exist_ok=False);source_root=Path(source_root)
    types=validate_classify_C_types(spec,slots,source_root,out/'actual-C-types');rejected=[]
    from native_flow import Image
    def bad(label,s=spec,b=body):
        candidate=Image(b,base,memory.start,memory.code_end,memory.opcodes)
        try:validated_classify_slots(b,base,s,candidate)
        except ValueError as e:rejected.append(dict(case=label,reason=str(e)))
        else:raise AssertionError('accepted forged Classify provenance '+label)
    s=copy.deepcopy(spec);s['ROM_dictionary_classify_method_slots'].pop();bad('missing-field',s)
    s=copy.deepcopy(spec);s['ROM_dictionary_classify_method_slots'].append(s['ROM_dictionary_classify_method_slots'][0]);bad('duplicate-field',s)
    s=copy.deepcopy(spec);s['ROM_dictionary_classify_method_slots'][0]['index']=10;bad('outside-captured-kind',s)
    s=copy.deepcopy(spec);s['ROM_dictionary_classify_method_slots'][0]['original_target']='0x20589c8';bad('interior-target',s)
    s=copy.deepcopy(spec);next(f for f in s['functions']if f['name']=='native_dictionary_ClassifyBuiltin0')['return']='unsigned char';bad('Open-status-return-is-not-Classify',s)
    s=copy.deepcopy(spec);s['functions']=[f for f in s['functions']if f['name']!='native_dictionary_ClassifyBuiltin9'];bad('partial-family',s)
    s=copy.deepcopy(spec);next(f for f in s['functions']if f['name']=='native_dictionary_ClassifyPath')['return']='unsigned char';bad('narrow-dispatcher-result',s)
    b=bytearray(body);b[TABLE-base]^=2;bad('changed-original-table',b=bytes(b))
    b=bytearray(body);b[0x204cb62-base]^=0x10;bad('changed-original-kind9-bound',b=bytes(b))
    b=bytearray(body);b[0x204cb7c-base+1]^=1;bad('forged-CALL_D-in-place-of-normal-CALL',b=bytes(b))
    b=bytearray(body);b[0x20589c6-base]^=0x10;bad('changed-original-leaf-zero-to-one',b=bytes(b))
    no_classify=copy.deepcopy(spec);no_classify.pop('ROM_dictionary_classify_method_slots');no_classify['functions']=[f for f in no_classify['functions']if not f['name'].startswith('native_dictionary_ClassifyBuiltin')and f['name']!='native_dictionary_ClassifyPath']
    assert validated_classify_slots(body,base,no_classify,memory)=={}
    # Reject a cast which would conceal a wrong producer type from C itself.
    cast=out/'cast-source';cast.mkdir()
    for p in source_root.glob('*.h'):shutil.copy2(p,cast/p.name)
    for name in('dictionary_classifier_builtin.c','dictionary_classifier.c'):shutil.copy2(source_root/name,cast/name)
    original=(source_root/'dictionary_classifier_table.c').read_text()
    changed=original.replace('native_dictionary_ClassifyBuiltin0,','(native_dictionary_classifier_method)native_dictionary_ClassifyBuiltin0,')
    assert changed!=original;(cast/'dictionary_classifier_table.c').write_text(changed)
    try:validate_classify_C_types(spec,slots,cast,out/'cast-AST')
    except ValueError as e:rejected.append(dict(case='explicit-function-pointer-cast',reason=str(e)))
    else:raise AssertionError('Classify initializer explicit cast was accepted')
    # The void word-output type alone cannot prove each original0/1 policy.
    (cast/'dictionary_classifier_table.c').write_text(original)
    leaves=(source_root/'dictionary_classifier_builtin.c').read_text()
    wrong=leaves.replace('*out=0;','*out=1;',1)
    assert wrong!=leaves;(cast/'dictionary_classifier_builtin.c').write_text(wrong)
    try:validate_classify_C_types(spec,slots,cast,out/'wrong-leaf-AST')
    except ValueError as e:rejected.append(dict(case='right-type-wrong-leaf-output',reason=str(e)))
    else:raise AssertionError('Classify wrong0/1 leaf output accepted')
    from link_c_module import config
    compiler_rejected=[]
    for label,typ in(('byte-output','void(*)(unsigned char*)'),('word-address-erasure','void(*)(unsigned)'),('wrong-status-return','unsigned(*)(unsigned*)'),('Open-signature','unsigned char(*)(int,unsigned char*)'),('signed-output-word','void(*)(int*)')):
        q=out/(label+'.c');q.write_text('#include "native_dictionary_classifier.h"\n_Static_assert(__builtin_types_compatible_p(native_dictionary_classifier_method,'+typ+'),"wrong Classify callback type");\n')
        result=subprocess.run([str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-fsyntax-only','-I',str(source_root),str(q)],capture_output=True)
        (out/(label+'.log')).write_bytes(result.stdout+result.stderr)
        assert result.returncode and b'static assertion failed'in result.stderr;compiler_rejected.append(label)
    split_proof=None
    if native is not None:
        from typed_dictionary_configure_methods import split_configure_data_source,configure_layout
        from typed_dictionary_count_methods import split_count_data_source,count_layout
        native=Path(native);data=(native/'data.s').read_text();layout=(native/'subsystems.ld').read_text()
        split=split_classify_data_source(split_count_data_source(split_configure_data_source(split_dictionary_data_source(data,True),True),True),True)
        linked=classify_layout(count_layout(configure_layout(dictionary_layout(layout,True),True),True),True)
        assert '.native_rodata_tail_before_classifier'in split and '.cdata_dictionary_classify_methods'in linked
        split_proof=dict(Classify40_removed_once=True,all_original_Open_Count_Configure_sections_retained=True,full_byte_preservation_requires_real_whole_builder=True)
    report=dict(result='PASS_INDEPENDENT_CLASSIFY_PROVENANCE_TYPES_AND_REJECTIONS',methods=10,actual_C_types=types,forged_or_cast_rejections=rejected,compiler_type_rejections=compiler_rejected,split_layout_proof=split_proof,Classify_callback_delayed=False,Open_contract_unchanged=True,VM=False,actual_Classify_method_execution_claimed=False)
    (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n');return report

def main():
    from build_system_c import ROOT,config
    from native_flow import Image
    p=argparse.ArgumentParser();p.add_argument('--out',default='dictionary-classify-method-contracts');args=p.parse_args()
    F=ROOT/'firmware-rebuild';native=F/'build/system-linked/native'
    with gzip.open(native/'opcode-map.json.gz','rt')as f:op=json.load(f)['entries']
    body=config.SOURCE.read_bytes()[64:];memory=Image(body,0x2000000,0x2000e54,0x2099016,op)
    spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text())
    print(json.dumps(verify_classify_contracts(spec,body,0x2000000,memory,flat_sources(F/'src'),F/'build'/args.out,native),indent=2))
if __name__=='__main__':main()
