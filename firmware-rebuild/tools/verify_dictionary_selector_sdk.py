"""Exact Selector/Help/EmptyMessages SDK gates; no firmware link or guest.

Builders retain their private 52-byte creation record. Genuine SDK callback
types and field positions are checked separately; anonymous private records
are not falsely declared nominally identical to SDK tagged records.
"""
import source_tree
from pathlib import Path
import argparse, ast, gzip, hashlib, json, os, re, subprocess, sys

sys.dont_write_bytecode = True
F = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(F.parent/'firmware-rebuild/tools'))
import config

NEW = [
    ('native_dictionary_SelectSource', 'int(*)(int,unsigned)', 'dictionary_source_selector.c', 0x204452c, 0x20445ac, 'int'),
    ('native_dictionary_BuildSourceSelector', 'void(*)(volatile native_gui_main_create*)', 'dictionary_source_selector.c', 0x20444c2, 0x204452c, 'void'),
    ('native_dictionary_SourceSelectorProc', 'int(*)(int,int,unsigned,unsigned)', 'dictionary_source_selector.c', 0x20445ac, 0x20446ec, 'int'),
    ('native_gui_help_BuildMain', 'void(*)(volatile native_gui_main_create*)', 'gui_help.c', 0x2038f24, 0x2038f8a, 'void'),
    ('native_gui_help_Proc', 'int(*)(int,int,unsigned,unsigned)', 'gui_help.c', 0x2038dec, 0x2038f24, 'int'),
    ('native_gui_Help', 'void(*)(int,unsigned char*)', 'gui_help.c', 0x2038ff0, 0x203909e, 'void'),
    ('native_gui_EmptyMessages', 'unsigned(*)(int)', 'gui_empty_messages.c', 0x2037dc6, 0x2037e48, 'unsigned'),
]
CALLS = {
    'native_dictionary_SelectSource': {'native_dictionary_BuildSourceSelector', 'native_gui_CreateMainWindow', 'native_gui_GetMessage', 'native_gui_TranslateMessage', 'native_gui_DispatchMessage', 'native_gui_MainWindowCleanup', 'native_gui_EmptyMessages', 'native_gui_PostMessage'},
    'native_dictionary_BuildSourceSelector': {'native_gui_GetSysPixelIndex'},
    'native_dictionary_SourceSelectorProc': {'native_gui_BeginPaint', 'native_gui_PutImageArea', 'native_gui_EndPaint', 'native_gui_PostMessage', 'native_gui_Help', 'native_gui_DestroyMainWindow', 'native_gui_PostQuitMessage', 'native_gui_DefaultMainWinProc'},
    'native_gui_help_BuildMain': {'native_gui_GetSysPixelIndex'},
    'native_gui_help_Proc': {'native_gui_GetClientRect', 'native_gui_CreateWindowEx', 'native_gui_SetFocus', 'native_gui_SendMessage', 'native_gui_DestroyControl', 'native_gui_DestroyMainWindow', 'native_gui_PostQuitMessage', 'native_gui_DefaultMainWinProc'},
    'native_gui_Help': {'native_gui_ShowWindow', 'native_gui_messagebox_InputFiltered', 'native_gui_messagebox_CloseIME', 'native_gui_help_BuildMain', 'native_gui_CreateMainWindow', 'native_gui_SendMessage', 'native_gui_GetMessage', 'native_gui_TranslateMessage', 'native_gui_DispatchMessage', 'native_gui_MainWindowCleanup', 'native_gui_InvalidateRect', 'native_launcher_restore_input'},
    'native_gui_EmptyMessages': {'native_gui_internal_MessageQueue', 'native_gui_block_free'},
}

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def walk(node):
    yield node
    for child in node.get('inner', []): yield from walk(child)

def inspect_body(decl, typedefs):
    if any(c.get('kind') == 'NakedAttr' for c in decl.get('inner', [])):
        raise ValueError('naked business definition')
    body = next(c for c in decl['inner'] if c.get('kind') == 'CompoundStmt')
    calls = []
    for node in walk(body):
        kind = node.get('kind')
        if kind in ('GCCAsmStmt', 'MSAsmStmt'): raise ValueError('business assembly statement')
        if kind in ('CStyleCastExpr', 'ImplicitCastExpr'):
            info = node.get('type', {})
            types = ' '.join(info.get(k, '') for k in ('qualType', 'desugaredQualType'))
            for name, underlying in typedefs.items():
                if re.search(r'\b'+re.escape(name)+r'\b', types): types += ' '+underlying
            if re.search(r'\(\s*\*', types):
                if kind != 'ImplicitCastExpr' or node.get('castKind') != 'FunctionToPointerDecay':
                    raise ValueError('function-pointer ABI cast')
        if kind == 'CallExpr':
            refs = [n.get('referencedDecl', {}) for n in walk(node['inner'][0]) if n.get('kind') == 'DeclRefExpr']
            if len(refs) != 1 or refs[0].get('kind') != 'FunctionDecl':
                raise ValueError('unproved indirect business call')
            calls.append(refs[0]['name'])
    return calls

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default='dictionary-selector-SDK')
    parser.add_argument('--main-dir', type=Path, default=F/'build/system-linked/C')
    args = parser.parse_args()
    out = (F/'build'/args.out).resolve()
    assert out.is_relative_to((F/'build').resolve()), 'output must stay inside own stage build'
    out.mkdir(parents=True, exist_ok=False)
    src = F/'src'; sdk = Path(os.environ['BBK9288S_SDK_INCLUDE']).resolve()
    profile = F/'profiles/system-c-recovery-9288s.json'
    source_paths = sorted([*src.rglob('*.c'), *src.rglob('*.h')])
    before = {str(p): sha(p) for p in source_paths}
    profile_hash = sha(profile)
    sdk_hashes = {p.relative_to(sdk).as_posix(): sha(p) for p in sorted(sdk.rglob('*')) if p.is_file()}
    spec = json.loads(profile.read_text(encoding='utf-8'))
    entries = {f['name']: f for f in spec['functions']}
    for name, _, filename, start, end, result in NEW:
        row = entries[name]
        assert (row['source'], int(row['start'], 16), int(row['end'], 16), row['return']) == (filename, start, end, result), row
    assert 'dictionary_backend_SelectSource' not in spec['bindings']
    assert 'dictionary_backend_SelectSource' not in spec['imports']
    compiler = config.TOOLCHAIN/'clang.exe'
    assert sha(compiler) == '14b9f8f64aa8f4d5791411fb6806e6496c648bdabbbaf34b8e1d5a6cd5344a6e'
    module = json.loads((args.main_dir/'C-probe.json').read_text(encoding='utf-8'))
    assert module['profile_sha256'] == profile_hash, 'main object profile changed'
    prefix_path = F/'tools/verify_gui_lifecycle_sdk.py'
    tree = ast.parse(prefix_path.read_text(encoding='utf-8'))
    prefix = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                  and any(isinstance(t, ast.Name) and t.id == 'prefix' for t in n.targets))
    prefix = '#define GUI_MENU_SUPPORT_USE_SDK_TYPES\n#define GUI_MENU_LIFECYCLE_USE_SDK_TYPES\n'+prefix+'\n#undef FN\n#include "gui/guiMsg.h"\n'
    includes = ('#include "native_dictionary_source_selector.h"\n#include "native_gui_help.h"\n'
                '#include "native_gui_queue.h"\n#include "system_settings_abi.h"\n'
                'void native_gui_help_BuildMain(volatile native_gui_main_create*);\n'
                'int native_gui_help_Proc(int,int,unsigned,unsigned);\n')
    checks = ''.join('_Static_assert(__builtin_types_compatible_p(__typeof__(&'+n+'),'+t+'),"exact '+n+'");\n' for n,t,*_ in NEW)
    checks += ('_Static_assert(__builtin_types_compatible_p(native_dictionary_select_call *,__typeof__(&native_dictionary_SelectSource)),"shared selector contract");\n'
               '_Static_assert(sizeof(native_gui_main_create)==52 && __builtin_offsetof(native_gui_main_create,callback)==24,"private create52 callback24");\n'
               '_Static_assert(__builtin_types_compatible_p(__typeof__(&native_home_proc),int(*)(int,int,unsigned,unsigned)),"launcher signed callback with two private words");\n'
               '_Static_assert(__builtin_types_compatible_p(__typeof__(&settings_backend_Help),void(*)(unsigned,unsigned)),"settings converter retains private words");\n')
    layouts = [('style','dwStyle'),('exstyle','dwExStyle'),('caption','spCaption'),('menu','hMenu'),('icon','hIcon'),('host','hHosting'),('callback','MainWindowProc'),('left','lx'),('top','ty'),('right','rx'),('bottom','by'),('background','iBkColor'),('additional_data','dwAddData')]
    sdk_checks = ('_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_SourceSelectorProc),T_GUI_WndProc),"selector genuine WndProc");\n'
                  '_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_help_Proc),T_GUI_WndProc),"help genuine WndProc");\n'
                  '_Static_assert(__builtin_types_compatible_p(__typeof__(((native_gui_main_create*)0)->callback),T_GUI_WndProc),"private callback genuine type");\n'
                  '_Static_assert(__builtin_types_compatible_p(__typeof__(((T_GUI_MainWinCreate*)0)->MainWindowProc),T_GUI_WndProc),"SDK callback nominal type");\n'
                  '_Static_assert(sizeof(T_GUI_MainWinCreate)==52 && __builtin_offsetof(T_GUI_MainWinCreate,MainWindowProc)==24,"genuine create52 callback24");\n'
                  '_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_Help),__typeof__(((T_GUI_RelocationTable*)0)->Help)),"genuine Help1 contract");\n'
                  '_Static_assert(__builtin_offsetof(T_GUI_RelocationTable,Help)==0x5bc,"genuine Help1 slot");\n'
                  '_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_EmptyMessages),__typeof__(((T_GUI_RelocationTable*)0)->EmptyMessages)),"genuine EmptyMessages");\n'
                  '_Static_assert(__builtin_offsetof(T_GUI_RelocationTable,EmptyMessages)==0x5c,"genuine EmptyMessages slot");\n'
                  '_Static_assert(sizeof(native_gui_queue_fields)==sizeof(T_MSG_MsgQueue),"genuine queue164");\n')
    sdk_checks += ''.join('_Static_assert(__builtin_offsetof(native_gui_main_create,'+p+')==__builtin_offsetof(T_GUI_MainWinCreate,'+s+'),"create field '+p+'");\n' for p,s in layouts)
    for p,s in [('notify_head','pFirstNotifyMsg'),('notify_tail','pLastNotifyMsg'),('read_index','ReadPos'),('write_index','WritePos'),('timer_windows','TimerOwner'),('timer_ids','TimerID'),('free_timer_slots','TimerMask')]:
        sdk_checks += '_Static_assert(__builtin_offsetof(native_gui_queue_fields,'+p+')==__builtin_offsetof(T_MSG_MsgQueue,'+s+'),"queue field '+p+'");\n'
    common = includes+checks
    force = out/'genuine-SDK.h'; force.write_text(prefix+common+sdk_checks, encoding='utf-8')
    env = dict(os.environ)
    for key in ('CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','OBJC_INCLUDE_PATH','CLANG_RESOURCE_DIR'): env.pop(key,None)
    base = [str(compiler),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path',*source_tree.sources(src).includes]
    commands=[]
    def run(label,tail,reject=False):
        argv=base+tail; result=subprocess.run(argv,capture_output=True,env=env)
        (out/(label+'.log')).write_bytes(result.stdout+result.stderr)
        commands.append(dict(label=label,argv=argv,exit_code=result.returncode))
        if reject: assert result.returncode!=0 and b'static assertion failed' in result.stderr,(label,result.stderr.decode(errors='replace'))
        else: assert result.returncode==0,(label,result.stderr.decode(errors='replace'))
        return result.stdout
    roles=[('private',[]),('genuine-SDK',['-I',str(sdk),'-include',str(force)])]
    objects=[]; definitions=[]
    for filename in ('gui_help.c','dictionary_source_selector.c','gui_empty_messages.c'):
        outputs=[]
        for role,extra in roles:
            stem=Path(filename).stem+'-'+role; obj=out/(stem+'.o')
            run(stem,extra+['-MD','-MF',str(out/(stem+'.d')),'-c',str(source_tree.sources(src).file(filename)),'-o',str(obj)])
            outputs.append(obj.read_bytes())
            raw=run(stem+'-AST',extra+['-Xclang','-ast-dump=json','-fsyntax-only',str(source_tree.sources(src).file(filename))])
            with gzip.open(out/(stem+'-AST.json.gz'),'wb') as stream: stream.write(raw)
            tree=json.loads(raw)
            typedefs={n['name']:n['type'].get('desugaredQualType',n['type'].get('qualType','')) for n in tree.get('inner',[]) if n.get('kind')=='TypedefDecl' and n.get('name')}
            wanted={n for n,_,source,*_ in NEW if source==filename}; found=set()
            for node in tree.get('inner',[]):
                if node.get('kind')!='FunctionDecl' or node.get('name') not in wanted or not any(c.get('kind')=='CompoundStmt' for c in node.get('inner',[])): continue
                name=node['name']; calls=inspect_body(node,typedefs)
                assert set(calls)==CALLS[name],(name,calls)
                found.add(name)
                definitions.append(dict(name=name,source=filename,role=role,actual_type=node['type']['qualType'],parameter_types=[c['type']['qualType'] for c in node['inner'] if c.get('kind')=='ParmVarDecl'],direct_calls=sorted(set(calls)),direct_call_sites=len(calls),business_asm=False,naked=False,function_pointer_ABI_cast=False,AST_sha256=hashlib.sha256(raw).hexdigest()))
            assert found==wanted,(filename,found,wanted)
        main_obj=args.main_dir/(Path(filename).stem+'.o')
        assert outputs[0]==outputs[1]==main_obj.read_bytes(),filename+' private/SDK/main objects differ'
        objects.append(dict(source=filename,source_sha256=sha(source_tree.sources(src).file(filename)),main_object=str(main_obj),bytes=len(outputs[0]),sha256=sha(main_obj),private_genuine_SDK_main_entire_objects_identical=True))
    for role,extra in roles:
        probe=out/('positive-'+role+'.c'); probe.write_text(common if role=='private' else '',encoding='utf-8')
        run('positive-'+role,extra+['-fsyntax-only',str(probe)])
    negatives=[
        ('selector-byte-attribute','native_dictionary_SelectSource','int(*)(int,unsigned char)'),
        ('private-caller-byte-attribute','native_dictionary_select_call','int(*)(int,unsigned char)'),
        ('selector-unsigned-parent','native_dictionary_SelectSource','int(*)(unsigned,unsigned)'),
        ('selector-builder-nonvolatile','native_dictionary_BuildSourceSelector','void(*)(native_gui_main_create*)'),
        ('selector-proc-unsigned-return','native_dictionary_SourceSelectorProc','unsigned(*)(int,int,unsigned,unsigned)'),
        ('selector-proc-unsigned-message','native_dictionary_SourceSelectorProc','int(*)(int,unsigned,unsigned,unsigned)'),
        ('help-builder-erased-record','native_gui_help_BuildMain','void(*)(unsigned)'),
        ('help-proc-unsigned-window','native_gui_help_Proc','int(*)(unsigned,int,unsigned,unsigned)'),
        ('help-readonly-text','native_gui_Help','void(*)(int,const unsigned char*)'),
        ('help-erased-text','native_gui_Help','void(*)(int,unsigned)'),
        ('help-invented-return','native_gui_Help','int(*)(int,unsigned char*)'),
        ('empty-signed-BOOL','native_gui_EmptyMessages','int(*)(int)'),
        ('empty-unsigned-window','native_gui_EmptyMessages','unsigned(*)(unsigned)'),
    ]
    callers=[]
    for filename in ('dictionary_application.c','dictionary_search_application.c'):
        product=args.main_dir/(Path(filename).stem+'.o')
        for role,extra in roles:
            stem=Path(filename).stem+'-'+role
            obj=out/(stem+'.o')
            run(stem,extra+['-c',str(source_tree.sources(src).file(filename)),'-o',str(obj)])
            assert obj.read_bytes()==product.read_bytes(),filename+' selector caller bytes differ'
            raw=run(stem+'-AST',extra+['-Xclang','-ast-dump=json','-fsyntax-only',str(source_tree.sources(src).file(filename))])
            matches=[]
            for node in walk(json.loads(raw)):
                if node.get('kind')!='CallExpr': continue
                inner=node['inner']
                refs=[n.get('referencedDecl',{}) for n in walk(inner[0]) if n.get('kind')=='DeclRefExpr']
                if not any(r.get('name')=='native_dictionary_SelectSource' for r in refs): continue
                assert len(refs)==1 and refs[0]['kind']=='FunctionDecl'
                assert [v['type']['qualType'] for v in inner[1:]]==['int','unsigned int']
                assert inner[2].get('castKind')=='IntegralCast'
                assert inner[2]['inner'][0]['type']['qualType']=='unsigned char'
                matches.append(node)
            assert len(matches)==1,(filename,role,len(matches))
            callers.append(dict(source=filename,role=role,sha256=sha(obj),AST_sha256=hashlib.sha256(raw).hexdigest(),calls=1,source_word='unsigned int'))
    rejected=[]
    for label,name,wrong in negatives:
        actual='native_dictionary_select_call *' if name=='native_dictionary_select_call' else '__typeof__(&'+name+')'
        probe=out/(label+'.c'); probe.write_text(common+'_Static_assert(__builtin_types_compatible_p('+actual+','+wrong+'),"intentional wrong interface");\n',encoding='utf-8')
        for role,extra in roles: run(label+'-'+role,extra+['-fsyntax-only',str(probe)],True)
        rejected.append(dict(case=label,function=name,wrong_type=wrong,rejected_in_private_and_genuine_SDK=True))
    for label,expr in [('wrong-main-create48','sizeof(native_gui_main_create)==48'),('wrong-callback20','__builtin_offsetof(native_gui_main_create,callback)==20')]:
        probe=out/(label+'.c'); probe.write_text(common+'_Static_assert('+expr+',"intentional wrong layout");\n',encoding='utf-8')
        for role,extra in roles: run(label+'-'+role,extra+['-fsyntax-only',str(probe)],True)
        rejected.append(dict(case=label,rejected_in_private_and_genuine_SDK=True))
    guards=[]
    for label,code in [('assembly','void audit_subject(void){__asm__ volatile("nop");}\n'),('naked','__attribute__((naked)) void audit_subject(void){__asm__ volatile("nop");}\n'),('erased-function-pointer','typedef int(*audit_proc)(int);int audit_subject(unsigned p){audit_proc q=(audit_proc)p;return q(1);}\n')]:
        probe=out/('AST-guard-'+label+'.c');probe.write_text(code,encoding='utf-8')
        raw=run('AST-guard-'+label,['-Xclang','-ast-dump=json','-fsyntax-only',str(probe)])
        tree=json.loads(raw); decl=next(n for n in tree['inner'] if n.get('kind')=='FunctionDecl' and n.get('name')=='audit_subject')
        typedefs={n['name']:n['type']['qualType'] for n in tree['inner'] if n.get('kind')=='TypedefDecl'}
        try: inspect_body(decl,typedefs)
        except ValueError as error: guards.append(dict(case=label,reason=str(error)))
        else: raise AssertionError('AST guard accepted '+label)
    refs=[]
    for p in source_paths:
        for number,line in enumerate(p.read_bytes().splitlines(),1):
            assert b'dictionary_backend_SelectSource' not in line
            if line.strip() in (b'native_dictionary_select_call native_dictionary_SelectSource;', b'(void)native_dictionary_SelectSource((int)DICT_WINDOW,DICT_SOURCE);'):
                refs.append(dict(source=p.name,line=number,text=line.decode('ascii',errors='backslashreplace')))
    assert len(refs)==3 and {r['source'] for r in refs}=={'native_dictionary_source_selector.h','dictionary_application.c','dictionary_search_application.c'},refs
    header=(source_tree.sources(src).file('native_dictionary_apps.h')).read_text(encoding='utf-8')
    assert '#define DICT_SOURCE DICT_BYTE(BBK_DICT_VIEW_ADDR(selected_source))' in header and 'volatile unsigned char' in header
    viewer=(source_tree.sources(src).file('native_dictionary_view_ram.h')).read_text(encoding='ascii')
    assert 'BBK_DICT_VIEW_ADDR(selected_source)==0x238739cu' in viewer
    original=config.SOURCE.read_bytes()
    assert hashlib.sha256(original).hexdigest()=='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
    original_instructions=[]
    for address,raw,meaning in [(0x2044532,'71d13cd0f734','raw R7 byte-store to22E303C'),(0x2047b0a,'c3d19cd3f724','first native caller ld.ub R7 from238739C'),(0x2047b10,'f8dfe5df0c1c','first native caller CALL204452C'),(0x204c38e,'c3d19cd3f724','second native caller ld.ub R7 from238739C'),(0x204c394,'f8dfc0dfca1c','second native caller CALL204452C')]:
        at=64+address-0x2000000; assert original[at:at+len(bytes.fromhex(raw))].hex()==raw
        original_instructions.append(dict(address=hex(address),raw_bytes=raw,meaning=meaning))
    # The home callback passes its signed window directly to Help1.
    home_calls=[]
    for role,extra in roles:
        label='launcher_home-'+role
        obj=out/(label+'.o')
        run(label,extra+['-c',str(source_tree.sources(src).file('launcher_home.c')),'-o',str(obj)])
        assert obj.read_bytes()==(args.main_dir/'launcher_home.o').read_bytes()
        raw=run(label+'-AST',extra+['-Xclang','-ast-dump=json','-fsyntax-only',str(source_tree.sources(src).file('launcher_home.c'))])
        homes=[n for n in json.loads(raw)['inner'] if n.get('kind')=='FunctionDecl' and n.get('name')=='native_home_proc' and any(c['kind']=='CompoundStmt' for c in n.get('inner',[]))]
        assert len(homes)==1
        calls=[n['inner'] for n in walk(homes[0]) if n.get('kind')=='CallExpr' and any(c.get('referencedDecl',{}).get('name')=='native_gui_Help' for c in walk(n['inner'][0]))]
        assert len(calls)==1
        args_help=[c['type']['qualType'] for c in calls[0][1:]]
        assert args_help==['int','unsigned char *'],args_help
        window=calls[0][1]
        assert window['castKind']=='LValueToRValue' and window['inner'][0]['referencedDecl']['id']==next(n['id'] for n in homes[0]['inner'] if n['kind']=='ParmVarDecl')
        home_calls.append(dict(role=role,callee='native_gui_Help',argument_types=args_help,first_parameter_used_directly=True,sha256=sha(obj),AST_sha256=hashlib.sha256(raw).hexdigest()))
    adapter_products=[]
    for name in ('launcher_home','settings_options','system_settings_main'):
        obj=args.main_dir/(name+'.o');assert obj.exists()
        adapter_products.append(dict(source=name+'.c',source_sha256=sha(source_tree.sources(src).file((name+'.c'))),main_object=str(obj),sha256=sha(obj),bytes=obj.stat().st_size,recompiled_here=False))
    assert before=={str(p):sha(p) for p in source_paths},'production C/header changed'
    assert profile_hash==sha(profile),'profile changed'
    assert sdk_hashes=={p.relative_to(sdk).as_posix():sha(p) for p in sorted(sdk.rglob('*')) if p.is_file()},'SDK changed'
    report=dict(result='PASS_SELECTOR_HELP_EMPTY_EXACT_SDK_AND_PRIVATE_WORD_ABI',tool_sha256=sha(__file__),clang_sha256=sha(compiler),profile_sha256=profile_hash,
        new_interfaces=7,explicit_private_function_contracts=8,contracts=[dict(name=n,type=t) for n,t,*_ in NEW],shared_selector_contract='int(*)(int,unsigned)',actual_selector_callers=callers,
        genuine_SDK_checks=30,genuine_callback_type='T_GUI_WndProc',genuine_Help1_field='T_GUI_RelocationTable.Help@0x5BC',genuine_EmptyMessages_field='T_GUI_RelocationTable.EmptyMessages@0x05C',
        MainWinCreate_bytes=52,MainWindowProc_offset=24,builder_record_nominal_SDK_identity_claimed=False,creation_record_scope='Exact private builder pointer contracts; genuine field offsets and actual nominal callback types independently checked.',
        actual_whole_translation_units=objects,actual_AST_business_definitions=definitions,type_and_layout_negatives_rejected=rejected,AST_guard_negatives_rejected=guards,
        actual_native_fixed_input_instructions=original_instructions,current_private_caller_references=refs,current_source_flag_type='volatile unsigned char at238739C',SDK_PFUN_changed=False,ordinary_byte_adapter_required=False,
        existing_inline_adapter_main_products=adapter_products,actual_launcher_Help_callers=home_calls,existing_inline_adapters='Settings uses its inline conversion. Home uses the signed window argument directly.',
        SDK_include=str(sdk),SDK_headers_sha256=sdk_hashes,actual_SDK_prefix_source=str(prefix_path),actual_SDK_prefix_sha256=sha(prefix_path),production_source_hashes=before,
        production_C_headers_profile_SDK_unchanged=True,main_object_comparison_directory=str(args.main_dir),full_firmware_build_or_link=False,guest_or_physical_device=False,commands=commands,
        limits=['No new runtime acceptance; original/C/moved GUI/Help/modal behavior is a separate gate.','Legacy1000 scratch33 and Help raw state observations remain open.','Selector create failure, invalid queues and indices outside0..10 are not exercised.','Physical NAND/FTL/IRQ/model/hardware and whole-system C closure are not established.'])
    (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('SDK_headers_sha256','production_source_hashes','commands')},indent=2))

if __name__=='__main__': main()
