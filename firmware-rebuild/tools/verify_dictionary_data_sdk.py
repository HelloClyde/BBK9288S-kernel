"""Private dictionary-data ABI and genuine GUI/ROS SDK coexistence gates.

Down_Include does not supply nominal ffblk/FSystem/fseek declarations. These
checks never invent an SDK FS slot or claim that private FS types are public.
Only two whole production TUs and generated compile-time probes are compiled;
there is no linker, firmware build, guest, NAND or physical device operation.
"""
import source_tree
from pathlib import Path
import argparse, ast, gzip, hashlib, json, os, re, subprocess, sys

sys.dont_write_bytecode = True
F = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(F.parent/'firmware-rebuild/tools'))
import config

NEW = [
    ('native_dictionary_InitializeSearchRows', 'void(*)(void*)', 'dictionary_search_rows.c', 0x2049fe6, 0x204a084, 'void'),
    ('native_dictionary_OpenExternalSource', 'int(*)(const char*,unsigned char)', 'dictionary_external_source.c', 0x204cbee, 0x204ced2, 'int'),
    ('native_dictionary_SwapSourceBE16', 'int(*)(volatile unsigned char*)', 'dictionary_external_source.c', 0x204cf3a, 0x204cf5a, 'int'),
    ('native_dictionary_ReadSourceBE32', 'unsigned(*)(const volatile unsigned char*)', 'dictionary_external_source.c', 0x204cf7c, 0x204cfa6, 'unsigned'),
    ('native_dictionary_ReadSourceBE16', 'unsigned short(*)(const volatile unsigned char*)', 'dictionary_external_source.c', 0x204cfa6, 0x204cfbc, 'unsigned short'),
]
EXTERNAL_DEPS = [
    ('native_fs_fopen', 'struct u_FAT_FILE*(*)(const char*,const char*)'),
    ('native_fs_fclose', 'int(*)(struct u_FAT_FILE*)'),
    ('native_fs_fread', 'unsigned long(*)(void*,unsigned long,unsigned long,struct u_FAT_FILE*)'),
    ('native_fs_fseek', 'long(*)(struct u_FAT_FILE*,long,int)'),
    ('native_runtime_malloc', 'native_addr32(*)(unsigned)'),
    ('native_runtime_free', 'void(*)(native_addr32)'),
    ('native_runtime_memcpy', 'native_addr32(*)(native_addr32,native_addr32,unsigned)'),
    ('native_runtime_strcmp', 'int(*)(native_addr32,native_addr32)'),
    ('native_runtime_strcpy', 'native_addr32(*)(native_addr32,native_addr32)'),
]
ROWS_EXTRA_DEPS = [
    ('native_fs_findfirst', 'int(*)(const char*,unsigned,struct ffblk*)'),
    ('native_fs_findnext', 'int(*)(struct ffblk*)'),
    ('native_fs_findclose', 'int(*)(struct ffblk*)'),
    ('native_runtime_memset', 'native_addr32(*)(native_addr32,unsigned,unsigned)'),
]
ROWS_LAYOUT = [
    ('sizeof(struct ffblk)==544', 'ffblk544'),
    ('__builtin_offsetof(struct ffblk,ff_name)==18', 'ff_name18'),
    ('sizeof(((struct ffblk*)0)->ff_name)==520', 'ff_name520'),
    ('__builtin_offsetof(struct ffblk,ff_StartLump)==540', 'ff_StartLump540'),
    ('sizeof(native_dictionary_rows_workspace)==1064', 'rows workspace1064'),
    ('__builtin_offsetof(native_dictionary_rows_workspace,found)==0', 'rows found0'),
    ('__builtin_offsetof(native_dictionary_rows_workspace,full_path)==544', 'rows path544'),
    ('sizeof(native_dictionary_search_row)==256', 'row256'),
    ('__builtin_offsetof(native_dictionary_search_row,path)==0', 'row path0'),
]
FRAME_LAYOUT = [
    ('sizeof(native_dictionary_external_frame)==48', 'external frame48'),
    ('__builtin_offsetof(native_dictionary_external_frame,signature)==0', 'external signature0'),
    ('__builtin_offsetof(native_dictionary_external_frame,mode)==32', 'external mode32'),
    ('__builtin_offsetof(native_dictionary_external_frame,stream)==36', 'external stream36'),
    ('__builtin_offsetof(native_dictionary_external_frame,secondary_displacement)==40', 'external displacement40'),
    ('__builtin_offsetof(native_dictionary_external_frame,allocation)==44', 'external allocation44'),
]

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def walk(node):
    yield node
    for child in node.get('inner', []):
        yield from walk(child)

def inspect_body(decl, typedefs):
    """Reject business ASM, naked definitions, indirect calls and ABI casts."""
    if any(c.get('kind') == 'NakedAttr' for c in decl.get('inner', [])):
        raise ValueError('naked business definition')
    body = next(c for c in decl['inner'] if c.get('kind') == 'CompoundStmt')
    calls = []
    for node in walk(body):
        kind = node.get('kind')
        if kind in ('GCCAsmStmt', 'MSAsmStmt'):
            raise ValueError('business assembly statement')
        if kind in ('CStyleCastExpr', 'ImplicitCastExpr'):
            info = node.get('type', {})
            spellings = ' '.join(info.get(k, '') for k in ('qualType', 'desugaredQualType'))
            for name, underlying in typedefs.items():
                if re.search(r'\b'+re.escape(name)+r'\b', spellings):
                    spellings += ' '+underlying
            if re.search(r'\(\s*\*', spellings):
                if kind != 'ImplicitCastExpr' or node.get('castKind') != 'FunctionToPointerDecay':
                    raise ValueError('function-pointer ABI cast')
        if kind == 'CallExpr':
            refs = [n.get('referencedDecl', {}) for n in walk(node['inner'][0])
                    if n.get('kind') == 'DeclRefExpr']
            if len(refs) != 1 or refs[0].get('kind') != 'FunctionDecl':
                raise ValueError('unproved indirect business call')
            calls.append(refs[0]['name'])
    return calls

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default='dictionary-data-SDK')
    parser.add_argument('--main-dir', type=Path, default=F/'build/system-linked/C')
    args = parser.parse_args()
    out = (F/'build'/args.out).resolve()
    if not out.is_relative_to((F/'build').resolve()):
        raise ValueError('probe output must stay inside this stage build directory')
    out.mkdir(parents=True, exist_ok=False)
    src = F/'src'
    sdk = Path(os.environ['BBK9288S_SDK_INCLUDE']).resolve()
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
    compiler = config.TOOLCHAIN/'clang.exe'
    assert sha(compiler) == '14b9f8f64aa8f4d5791411fb6806e6496c648bdabbbaf34b8e1d5a6cd5344a6e'
    module = json.loads((args.main_dir/'C-probe.json').read_text(encoding='utf-8'))
    assert module['profile_sha256'] == profile_hash, 'main objects use another profile'
    prefix_path = F/'tools/verify_gui_lifecycle_sdk.py'
    prefix_tree = ast.parse(prefix_path.read_text(encoding='utf-8'))
    prefix = next(ast.literal_eval(n.value) for n in prefix_tree.body if isinstance(n, ast.Assign)
                  and any(isinstance(t, ast.Name) and t.id == 'prefix' for t in n.targets))
    prefix = '#define GUI_MENU_SUPPORT_USE_SDK_TYPES\n#define GUI_MENU_LIFECYCLE_USE_SDK_TYPES\n'+prefix+'\n#undef FN\n'
    contracts = [(n, t) for n, t, *_ in NEW]+EXTERNAL_DEPS+ROWS_EXTRA_DEPS
    includes = ('#include "native_dictionary_search_rows.h"\n'
                '#include "native_dictionary_external_source.h"\n'
                '#include "fs_mutation_abi.h"\n#include "fs_read_abi.h"\n')
    checks = ''.join('_Static_assert(__builtin_types_compatible_p(__typeof__(&'+n+'),'+t+'),"exact private '+n+'");\n' for n, t in contracts)
    layout = lambda rows: ''.join('_Static_assert('+expr+',"'+label+'");\n' for expr, label in rows)
    common = includes+checks+layout(ROWS_LAYOUT)
    sdk_checks = ('_Static_assert(sizeof(T_BOOL)==4 && sizeof(T_WORD)==4,"genuine SDK primitives");\n'
                  '_Static_assert(__builtin_types_compatible_p(native_proc4,T_GUI_WndProc),"genuine GUI callback coexistence");\n')
    force = out/'genuine-GUI-ROS-coexist.h'
    force.write_text(prefix+common+sdk_checks, encoding='utf-8')
    env = dict(os.environ)
    for key in ('CPATH', 'C_INCLUDE_PATH', 'CPLUS_INCLUDE_PATH', 'OBJC_INCLUDE_PATH', 'CLANG_RESOURCE_DIR'):
        env.pop(key, None)
    base = [str(compiler), '--target=s1c33-none-elf', '-Oz', '-ffreestanding', '-fno-builtin',
            '-fno-stack-protector', '-Werror', '-Wno-invalid-source-encoding',
            '-Wno-nonportable-include-path', *source_tree.sources(src).includes]
    commands = []
    def run(label, tail, reject=False):
        argv = base+tail
        result = subprocess.run(argv, capture_output=True, env=env)
        (out/(label+'.log')).write_bytes(result.stdout+result.stderr)
        commands.append(dict(label=label, argv=argv, exit_code=result.returncode))
        if reject:
            assert result.returncode != 0 and b'static assertion failed' in result.stderr, (label, result.stderr.decode(errors='replace'))
        else:
            assert result.returncode == 0, (label, result.stderr.decode(errors='replace'))
        return result.stdout
    roles = [('private', []), ('genuine-GUI-ROS-coexist', ['-I', str(sdk), '-include', str(force)])]
    objects = []
    ast_definitions = []
    expected_calls = {
        'native_dictionary_InitializeSearchRows': {'native_runtime_memcpy', 'native_runtime_memset', 'native_runtime_strcpy', 'native_fs_findfirst', 'native_fs_findnext', 'native_fs_findclose'},
        'native_dictionary_OpenExternalSource': {n for n, _ in EXTERNAL_DEPS} | {r[0] for r in NEW[2:]},
        **{r[0]: set() for r in NEW[2:]},
    }
    for filename in ('dictionary_search_rows.c', 'dictionary_external_source.c'):
        outputs = []
        for role, extra in roles:
            stem = Path(filename).stem+'-'+role
            obj = out/(stem+'.o')
            run(stem, extra+['-MD', '-MF', str(out/(stem+'.d')), '-c', str(source_tree.sources(src).file(filename)), '-o', str(obj)])
            outputs.append(obj.read_bytes())
            raw = run(stem+'-AST', extra+['-Xclang', '-ast-dump=json', '-fsyntax-only', str(source_tree.sources(src).file(filename))])
            with gzip.open(out/(stem+'-AST.json.gz'), 'wb') as stream:
                stream.write(raw)
            tree = json.loads(raw)
            typedefs = {n['name']: n['type'].get('desugaredQualType', n['type'].get('qualType', ''))
                        for n in tree.get('inner', []) if n.get('kind') == 'TypedefDecl' and n.get('name')}
            wanted = {n for n, _, source, *_ in NEW if source == filename}
            found = set()
            for node in tree.get('inner', []):
                if node.get('kind') != 'FunctionDecl' or node.get('name') not in wanted or not any(c.get('kind') == 'CompoundStmt' for c in node.get('inner', [])):
                    continue
                name = node['name']; calls = inspect_body(node, typedefs)
                assert set(calls) == expected_calls[name], (name, calls)
                found.add(name)
                ast_definitions.append(dict(source=filename, role=role, name=name, actual_type=node['type']['qualType'],
                    parameter_types=[c['type']['qualType'] for c in node['inner'] if c.get('kind') == 'ParmVarDecl'],
                    direct_calls=sorted(set(calls)), direct_call_sites=len(calls), business_asm=False, naked=False,
                    function_pointer_ABI_cast=False, AST_sha256=hashlib.sha256(raw).hexdigest()))
            assert found == wanted, (filename, found, wanted)
        main_obj = args.main_dir/(Path(filename).stem+'.o')
        assert outputs[0] == outputs[1] == main_obj.read_bytes(), filename+' private/SDK/main object bytes differ'
        objects.append(dict(source=filename, source_sha256=sha(source_tree.sources(src).file(filename)), main_object=str(main_obj),
            bytes=len(outputs[0]), sha256=sha(main_obj), private_SDK_coexist_main_whole_object_identical=True))
    for role, extra in roles:
        probe = out/('positive-'+role+'.c')
        probe.write_text((common if role == 'private' else '')+'#include "dictionary_external_source.c"\n'+layout(FRAME_LAYOUT), encoding='utf-8')
        run('positive-'+role, extra+['-fsyntax-only', str(probe)])
    negatives = [
        ('rows-return', 'native_dictionary_InitializeSearchRows', 'int(*)(void*)'),
        ('rows-erased-pointer', 'native_dictionary_InitializeSearchRows', 'void(*)(unsigned)'),
        ('external-unsigned-return', 'native_dictionary_OpenExternalSource', 'unsigned(*)(const char*,unsigned char)'),
        ('external-mode-word', 'native_dictionary_OpenExternalSource', 'int(*)(const char*,unsigned)'),
        ('external-extra-argument', 'native_dictionary_OpenExternalSource', 'int(*)(const char*,unsigned char,unsigned)'),
        ('swap-readonly', 'native_dictionary_SwapSourceBE16', 'int(*)(const volatile unsigned char*)'),
        ('read16-wide-return', 'native_dictionary_ReadSourceBE16', 'unsigned(*)(const volatile unsigned char*)'),
        ('read32-erased-pointer', 'native_dictionary_ReadSourceBE32', 'unsigned(*)(unsigned)'),
        ('findfirst-attribute-U8', 'native_fs_findfirst', 'int(*)(const char*,unsigned char,struct ffblk*)'),
        ('findfirst-byte-output', 'native_fs_findfirst', 'int(*)(const char*,unsigned,unsigned char*)'),
        ('fread-samewidth-nominal', 'native_fs_fread', 'unsigned(*)(void*,unsigned,unsigned,struct u_FAT_FILE*)'),
        ('fseek-unsigned-offset', 'native_fs_fseek', 'long(*)(struct u_FAT_FILE*,unsigned long,int)'),
        ('free-invented-return', 'native_runtime_free', 'unsigned(*)(native_addr32)'),
    ]
    rejected = []
    for label, name, wrong in negatives:
        probe = out/(label+'.c')
        probe.write_text(includes+'_Static_assert(__builtin_types_compatible_p(__typeof__(&'+name+'),'+wrong+'),"intentional wrong private ABI");\n', encoding='utf-8')
        for role, extra in roles:
            run(label+'-'+role, extra+['-fsyntax-only', str(probe)], reject=True)
        rejected.append(dict(case=label, function=name, wrong_type=wrong, rejected_in_both_modes=True))
    layout_rejected = []
    for label, expr, prefix_include in [
        ('rows-not1080', 'sizeof(native_dictionary_rows_workspace)==1080', includes),
        ('external-wrong-mode-offset', '__builtin_offsetof(native_dictionary_external_frame,mode)==36', '#include "dictionary_external_source.c"\n')]:
        probe = out/(label+'.c')
        probe.write_text(prefix_include+'_Static_assert('+expr+',"intentional wrong private layout");\n', encoding='utf-8')
        for role, extra in roles:
            run(label+'-'+role, extra+['-fsyntax-only', str(probe)], reject=True)
        layout_rejected.append(label)
    guard_negatives = []
    for label, code in [
        ('assembly', 'void audit_subject(void){__asm__ volatile("nop");}\n'),
        ('naked', '__attribute__((naked)) void audit_subject(void){__asm__ volatile("nop");}\n'),
        ('function-pointer-cast', 'typedef int(*audit_proc)(int); int audit_subject(unsigned p){audit_proc q=(audit_proc)p;return q(1);}\n')]:
        probe = out/('AST-guard-'+label+'.c');probe.write_text(code, encoding='utf-8')
        raw = run('AST-guard-'+label, ['-Xclang', '-ast-dump=json', '-fsyntax-only', str(probe)])
        tree = json.loads(raw)
        decl = next(n for n in tree['inner'] if n.get('kind') == 'FunctionDecl' and n.get('name') == 'audit_subject')
        typedefs = {n['name']: n['type']['qualType'] for n in tree['inner'] if n.get('kind') == 'TypedefDecl'}
        try:
            inspect_body(decl, typedefs)
        except ValueError as error:
            guard_negatives.append(dict(case=label, reason=str(error)))
        else:
            raise AssertionError('AST business guard accepted '+label)
    assert before == {str(p): sha(p) for p in source_paths}, 'production C/header changed during check'
    assert profile_hash == sha(profile), 'profile changed during check'
    assert sdk_hashes == {p.relative_to(sdk).as_posix(): sha(p) for p in sorted(sdk.rglob('*')) if p.is_file()}, 'pinned SDK changed'
    report = dict(result='PASS_DICTIONARY_DATA_PRIVATE_ABI_AND_GENUINE_GUI_ROS_SDK_COEXISTENCE',
        clang_sha256=sha(compiler), profile_sha256=profile_hash, tool_sha256=sha(__file__),
        new_private_function_contracts=5, external_existing_FS_runtime_contracts=9,
        additional_rows_existing_contracts=4, total_explicit_function_contracts=len(contracts),
        contracts=[dict(name=n, exact_private_type=t) for n, t in contracts],
        private_rows_workspace_bytes=1064, private_ffblk_bytes=544, private_path_bytes=520,
        private_external_frame_bytes=48, explicit_layout_assertions=len(ROWS_LAYOUT)+len(FRAME_LAYOUT),
        type_negative_cases_rejected=rejected, private_layout_negatives_rejected=layout_rejected,
        actual_whole_translation_units=objects, actual_AST_business_definitions=ast_definitions,
        AST_guard_negatives_rejected=guard_negatives, SDK_include=str(sdk), SDK_headers_sha256=sdk_hashes,
        actual_GUI_ROS_forced_prefix_source=str(prefix_path), actual_GUI_ROS_forced_prefix_sha256=sha(prefix_path),
        genuine_SDK_representative_checks=2,
        genuine_FS_slot_or_ffblk_nominal_contract_claimed=False,
        SDK_scope='Real pinned GUI/ROS headers coexist with both complete TUs and exact private FS/runtime declarations. Down_Include supplies no ffblk/FSystem/fseek nominal declarations; no genuine FS relocation-table slot/type is inferred.',
        whole_SDK_FS_coverage=False, production_C_header_and_profile_unchanged=True, SDK_unchanged=True,
        production_source_hashes=before, main_object_comparison_directory=str(args.main_dir),
        full_firmware_build_or_link=False, guest_or_physical_device=False, commands=commands,
        remaining='Actual original/C/moved filesystem/GUI behavior, resource lifetimes and whole-stack/physical-NAND acceptance remain separate.')
    (out/'validation.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k not in ('SDK_headers_sha256', 'production_source_hashes', 'commands')}, indent=2))

if __name__ == '__main__':
    main()
