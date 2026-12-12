"""Static real-TU rejection tests for generated C API declarations."""
from pathlib import Path
import argparse,copy,json,subprocess
from link_c_module import config
from c_type_introspection import parse_one,function_return_text
from native_api_registry import normalized_signature,prototype,unique_existing_declaration,verify_emitted_types,verify_native_declarations

def run(generated,source_root,out):
    generated=Path(generated);source_root=Path(source_root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    manifest=json.loads((generated/'API-registry-manifest.json').read_text());header=(generated/'native_recovered_api_prototypes.h').read_text()
    expected=manifest['actual_recovered_C_provider_signatures'];records=[]
    cache=out/'actual-generated-AST';cache.mkdir(exist_ok=True)
    parsed=parse_one(generated/'native_api_tables.c',cache,False,[source_root])
    actual={d['name']:d['signature']for d in parsed['declarations']}
    definitions={name:{'signature':sig}for name,sig in expected.items()}
    verified=verify_emitted_types(actual,manifest['slots'],definitions)
    for label,name,change,TU in [
        ('five_argument_count','native_gui_PeekPostMessage',lambda s:s['parameters'].pop(),'gui_dispatch.c'),
        ('pointer_return','native_gui_GetDC',lambda s:s.update({'return':'unsigned int'}),'gui_dc_lifecycle.c'),
        ('signed_message','native_gui_PostMessage',lambda s:s['parameters'].__setitem__(1,'unsigned int'),'gui_dispatch.c'),
        ('void_return','native_gui_SetInstantPaint',lambda s:s.update({'return':'unsigned int'}),'gui_paint_invalidation.c')]:
        sig=copy.deepcopy(expected[name]);change(sig);wrong=prototype(name,sig)
        good=manifest['C_prototypes'][name];assert good in header
        directory=out/label;directory.mkdir(exist_ok=True);bad=directory/'wrong.h';bad.write_text(header.replace(good,wrong))
        result=subprocess.run([str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-ffreestanding','-fno-builtin',
            '-Werror','-fsyntax-only','-include',str(bad),'-I',str(source_root),str(source_root/TU)],capture_output=True,text=True)
        assert result.returncode!=0 and 'conflicting types'in result.stderr,(label,result.stderr)
        (directory/'diagnostics.txt').write_text(result.stderr)
        records.append({'case':label,'result':'REJECTED_BY_ACTUAL_C_COMPILER','TU':TU})
    alias=next(r for r in manifest['slots']if r['C_provider']and r['C_provider']!=r['original_symbol'])
    changed=copy.deepcopy(actual);changed[alias['original_symbol']]['return']='unsigned long long'
    try:verify_emitted_types(changed,manifest['slots'],definitions)
    except ValueError as error:records.append({'case':'alias_return_width','result':'REJECTED','reason':str(error)})
    else:raise AssertionError('bad alias type accepted')
    # FS stat exemplifies an existing declaration at an unrecovered ASM
    # boundary. Keep its exact known C signature; incompatible ones must fail.
    stat={'return':'unsigned int','parameters':['unsigned int','unsigned int'],'variadic':False,'unspecified_parameters':False}
    one={'name':'native_fs_stat','signature':stat,'TU':'external_fs.c'}
    assert unique_existing_declaration('native_fs_stat',[one,copy.deepcopy(one)])['signature']==stat
    wrong=copy.deepcopy(one);wrong['signature']['return']='void'
    try:unique_existing_declaration('native_fs_stat',[one,wrong])
    except ValueError as error:records.append({'case':'native_FS_stat_conflicting_existing_declarations','result':'REJECTED','reason':str(error)})
    else:raise AssertionError('conflicting ASM declarations accepted')
    assert verify_native_declarations({'native_fs_stat':stat},{'native_fs_stat':stat})==1
    try:normalized_signature({'return':'void','parameters':['struct Unknown *'],'variadic':False,'unspecified_parameters':False},
        {'struct Unknown':{'tagged':False}},'anonymous')
    except ValueError as error:records.append({'case':'anonymous_record_not_erased','result':'REJECTED','reason':str(error)})
    else:raise AssertionError('anonymous record silently erased')
    try:normalized_signature({'return':'void','parameters':['struct Missing *'],'variadic':False,'unspecified_parameters':False},{},'missing')
    except ValueError as error:records.append({'case':'unresolved_record_not_erased','result':'REJECTED','reason':str(error)})
    else:raise AssertionError('unknown record silently erased')
    assert function_return_text('unsigned int (*(unsigned int, unsigned int))(int)')=='unsigned int (*)(int)'
    # Exercise returned-function-pointer extraction without typedef sugar.
    returned=out/'returned-function-pointer.c';returned.write_text('extern unsigned int (*f(unsigned int, unsigned int))(int);\n')
    data=parse_one(returned,cache,False)
    returned_type=next(d['signature']['return']for d in data['declarations']if d['name']=='f')
    assert returned_type=='unsigned int ( * ) ( int )',returned_type
    report={'result':'PASS','actual_recovered_slots_positive':verified,'intentional_rejections':len(records),
        'rejections':records,'declared_native_FS_stat_preserved_positive':True,'returned_function_pointer_real_AST_positive':True,
        'QEMU_or_matrix_or_full_build_run':False}
    (out/'API-generator-negative-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    return report

def main():
    p=argparse.ArgumentParser();p.add_argument('--generated',type=Path,required=True);p.add_argument('--source-root',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);a=p.parse_args();result=run(a.generated,a.source_root,a.out)
    print(json.dumps({k:v for k,v in result.items()if k!='rejections'},indent=2))

if __name__=='__main__':main()
