"""Reject forged dictionary table provenance and incompatible private C types."""
from legacy_sources import flat_sources
from pathlib import Path
import argparse,copy,gzip,hashlib,json,shutil,subprocess,tempfile
from build_system_c import config,ROOT
from native_flow import Image
from typed_dictionary_methods import (TABLE,CONSUMER,validated_dictionary_slots,
    validate_dictionary_C_types,split_dictionary_data_source,dictionary_layout)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',default='dictionary-method-contracts');args=parser.parse_args()
    F=ROOT/'firmware-rebuild';out=F/'build'/args.out;out.mkdir(parents=True,exist_ok=False)
    spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text(encoding='utf-8'))
    body=config.SOURCE.read_bytes()[64:];base=0x2000000
    with gzip.open(F/'build/system-linked/native/opcode-map.json.gz','rt')as stream:op=json.load(stream)['entries']
    memory=Image(body,base,0x2000e54,0x2099016,op)
    slots=validated_dictionary_slots(body,base,spec,memory);assert len(slots)==10
    types=validate_dictionary_C_types(spec,slots,flat_sources(F/'src'),out/'actual-C-types')
    rejected=[]
    def bad(label,s=spec,b=body):
        m=Image(b,base,0x2000e54,0x2099016,op)
        try:validated_dictionary_slots(b,base,s,m)
        except ValueError as e:rejected.append(dict(case=label,reason=str(e)))
        else:raise AssertionError('accepted forged provenance: '+label)
    s=copy.deepcopy(spec);s['ROM_dictionary_method_slots'].pop();bad('missing-field',s)
    s=copy.deepcopy(spec);s['ROM_dictionary_method_slots'].append(s['ROM_dictionary_method_slots'][0]);bad('duplicate-field',s)
    s=copy.deepcopy(spec);s['ROM_dictionary_method_slots'][0]['index']=10;bad('out-of-bounds-selector',s)
    s=copy.deepcopy(spec);s['ROM_dictionary_method_slots'][0]['original_target']='0x205893a';bad('interior-code-target',s)
    s=copy.deepcopy(spec);next(f for f in s['functions']if f['name']=='native_dictionary_OpenBuiltin0')['return']='unsigned';bad('erased-U8-return',s)
    s=copy.deepcopy(spec);s['functions']=[f for f in s['functions']if f['name']!='native_dictionary_OpenBuiltin9'];bad('partial-provider-family',s)
    b=bytearray(body);b[TABLE-base]^=2;bad('changed-original-table',b=bytes(b))
    b=bytearray(body);b[0x204cb10-base]^=0x10;bad('changed-original-unsigned-bound',b=bytes(b))
    s=copy.deepcopy(spec);s.pop('ROM_dictionary_method_slots');s['functions']=[f for f in s['functions']if not f['name'].startswith('native_dictionary_OpenBuiltin')];assert validated_dictionary_slots(body,base,s,memory)=={}
    # Test the actual AST validator with a cast that C itself would permit.
    cast_root=out/'cast-source';cast_root.mkdir()
    for p in (flat_sources(F/'src')).glob('*.h'):shutil.copy2(p,cast_root/p.name)
    shutil.copy2(flat_sources(F/'src')/'dictionary_open_methods.c',cast_root/'dictionary_open_methods.c')
    shutil.copy2(flat_sources(F/'src')/'dictionary_source_dispatch.c',cast_root/'dictionary_source_dispatch.c')
    text=(flat_sources(F/'src')/'dictionary_method_table.c').read_text(encoding='utf-8')
    text=text.replace('native_dictionary_OpenBuiltin0,','(native_dictionary_open_proc)native_dictionary_OpenBuiltin0,')
    assert text!=(flat_sources(F/'src')/'dictionary_method_table.c').read_text(encoding='utf-8')
    (cast_root/'dictionary_method_table.c').write_text(text,encoding='utf-8')
    try:validate_dictionary_C_types(spec,slots,cast_root,out/'cast-AST')
    except ValueError as e:rejected.append(dict(case='explicit-function-pointer-cast',reason=str(e)))
    else:raise AssertionError('explicit cast bypassed dictionary AST contract')
    compiler_rejected=[]
    prefix='#include "native_dictionary_services.h"\n'
    for label,decl in [('unsigned-window','unsigned char(*)(unsigned,unsigned char *)'),('void-return','void(*)(int,unsigned char *)'),('wide-return','unsigned(*)(int,unsigned char *)'),('const-output','unsigned char(*)(int,const unsigned char *)')]:
        src=out/(label+'.c');src.write_text(prefix+'_Static_assert(__builtin_types_compatible_p(native_dictionary_open_proc,'+decl+'),"incompatible dictionary callback");\n',encoding='utf-8')
        p=subprocess.run([str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-fsyntax-only','-I',str(flat_sources(F/'src')),str(src)],capture_output=True)
        (out/(label+'.log')).write_bytes(p.stdout+p.stderr)
        assert p.returncode and b'static assertion failed'in p.stderr
        compiler_rejected.append(label)
    # Exact removal/insertion of the forty-byte source record is qualified by
    # final link assertions and byte comparison in build_system_c as well.
    native=F/'build/system-linked/native'
    split=split_dictionary_data_source((native/'data.s').read_text(),True)
    assert '.native_rodata_tail_before_dictionary'in split and '.native_rodata_tail_after_dictionary'in split
    assert '.native_dictionary_open_methods'in dictionary_layout((native/'subsystems.ld').read_text(),True)
    from verify_dictionary_count_methods import verify_count_contracts
    count_report=verify_count_contracts(spec,body,base,memory,flat_sources(F/'src'),out/'Count10',native)
    from verify_dictionary_configure_methods import verify_configure_contracts
    configure_report=verify_configure_contracts(spec,body,base,memory,flat_sources(F/'src'),out/'Configure10',native)
    from verify_dictionary_classifier import verify_classify_contracts
    classify_report=verify_classify_contracts(spec,body,base,memory,flat_sources(F/'src'),out/'Classify10',native)
    report=dict(Classify10=classify_report,Configure10=configure_report,Count10=count_report,result='PASS_EXACT_DICTIONARY_METHOD_PROVENANCE_AND_C_TYPES',method_count=10,
        positive_C_types=types,forged_provenance_or_cast_rejected=rejected,compiler_type_negatives_rejected=compiler_rejected,
        default_without_methods_unchanged=True,private_table_not_a_public_SDK_API=True,
        actual_method_execution_verified_by_this_tool=False)
    (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report))
if __name__=='__main__':main()
