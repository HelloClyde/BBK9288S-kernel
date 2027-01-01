"""Generate ROM address registries with actual recovered C declarations.

The registry's erased function-pointer storage type is NEVER a call contract.
Unrecovered native assembly entries remain explicitly reported boundaries.
"""
from legacy_sources import flat_sources
from pathlib import Path
import multiprocessing, sys
from itertools import repeat
import argparse,collections,concurrent.futures,copy,hashlib,json,re,subprocess
from link_c_module import ROOT,config
from c_type_introspection import parse_one,parse_fresh
from native_variadic_abi import validate_native_variadic_declarations
from typed_api_adapters import ordinary_C_support,selected_API_adapters
from typed_C_support import validate_ordinary_C_support_C_types

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def collect(profile,source_root,out):
    cache=out/'C-types';cache.mkdir(parents=True,exist_ok=True)
    paths=sorted({(source_root/f['source']).resolve()for f in profile['functions']})
    if len({p.stem for p in paths})!=len(paths):raise ValueError('C source basenames collide in compiler object/AST cache')
    source_before={str(p):sha(p)for p in paths}
    headers_before={p.name:sha(p)for p in source_root.glob('*.h')}
    # Clang is followed by a large Python AST walk. Use processes for the
    # whole profile. Keep stdin, debuggers and small library calls usable.
    entry=getattr(sys.modules.get('__main__'),'__file__',None)
    spawn=(len(paths)>=60 and entry and Path(entry).is_file() and
           Path(entry).name in ('build_system_c.py','direct_c_link.py','native_api_registry.py') and
           not multiprocessing.current_process().daemon)
    executor=concurrent.futures.ProcessPoolExecutor if spawn else concurrent.futures.ThreadPoolExecutor
    with executor(max_workers=4)as pool:
        rows=list(pool.map(parse_fresh,paths,repeat(cache)))
    definitions={};all_declarations=collections.defaultdict(list);records={}
    for row in rows:
        for decl in row['declarations']:
            if decl['storage']=='static':continue
            all_declarations[decl['name']].append(decl)
            if decl['definition']:
                assert decl['name']not in definitions,decl['name']
                definitions[decl['name']]=decl
                records[decl['name']]=row['record_types']
    validate_native_variadic_declarations(profile,all_declarations)
    validate_ordinary_C_support_C_types(profile,definitions,rows)
    providers=[*profile['functions'],*ordinary_C_support(profile).values()]
    for f in providers:
        if f['name']not in definitions:raise ValueError('profile C provider has no actual definition: '+f['name'])
        expected=definitions[f['name']]['signature']
        for visible in all_declarations[f['name']]:
            if visible['signature']!=expected:
                raise ValueError('actual provider and C TU declaration disagree: '+f['name']+' in '+visible['TU'])
    for alias,value in profile.get('bindings',{}).items():
        if value not in definitions:continue
        for visible in all_declarations.get(alias,[]):
            if visible['signature']!=definitions[value]['signature']:
                raise ValueError('symbolic C binding declaration disagrees with provider: '+alias+' -> '+value)
    used_records=set()
    for decls in all_declarations.values():
        for decl in decls:
            sig=decl['signature']
            for value in [sig['return']]+sig['parameters']:
                used_records.update(re.findall(r'\b(?:struct|union)\s+[A-Za-z_]\w*',value))
    record_variants=collections.defaultdict(set)
    for row in rows:
        for name,record in row['record_types'].items():
            if record['complete']and name in used_records:
                record_variants[name].add(json.dumps({k:record[k]for k in ['tagged','fields','attributes']},sort_keys=True))
    conflicts=[name for name,variants in record_variants.items()if len(variants)>1]
    if conflicts:raise ValueError('complete C record definitions used by extern types differ across TUs: '+', '.join(conflicts))
    if {str(p):sha(p)for p in paths}!=source_before or {p.name:sha(p)for p in source_root.glob('*.h')}!=headers_before:
        raise ValueError('C provider sources/headers changed while collecting actual types')
    return definitions,all_declarations,records,rows

def public_contracts(source_root,out,type_headers=()):
    path=out/'native-public-declarations.c'
    headers=['native_subsystems.h',*type_headers]
    if len(set(headers))!=len(headers):raise ValueError('duplicate public C type header')
    for name in headers:
        if Path(name).name!=name or not name.endswith('.h')or not(source_root/name).is_file():
            raise ValueError('public C type header must be a real source-root header')
    path.write_text(''.join('#include \"'+str((source_root/name).resolve()).replace('\\','/')+'\"\n'for name in headers))
    cache=out/'public-C-types';cache.mkdir(exist_ok=True)
    row=parse_one(path,cache,False)
    return {d['name']:d for d in row['declarations']if d['storage']!='static'},row

def normalized_signature(signature,records,provider,public_aliases=None):
    tags=set();public_aliases=public_aliases or{}
    def one(value):
        for found in re.findall(r'\b(?:struct|union|enum)\s+[A-Za-z_]\w*',value):
            record=records.get(found)
            if found in public_aliases:
                value=re.sub(r'\b'+re.escape(found)+r'\b',public_aliases[found],value)
            elif record is not None and not record['tagged']:
                raise ValueError(provider+': anonymous '+found+' needs shared/public type or stable tag before export')
            elif record is None and not found.startswith('enum '):
                raise ValueError(provider+': record has no verified file-scope declaration: '+found)
            else:tags.add(found)
        return value
    result={'return':one(signature['return']),'parameters':[one(p)for p in signature['parameters']],
        'variadic':signature['variadic'],'unspecified_parameters':signature['unspecified_parameters']}
    return result,tags

def prototype(name,signature):
    params=', '.join(signature['parameters'])
    if signature['variadic']:params+=', ...'if params else'...'
    elif not params and not signature['unspecified_parameters']:params='void'
    ret=signature['return']
    if '( * )'in ret:
        return 'extern '+ret.replace('( * )','(*'+name+'('+params+'))',1)+';'
    return 'extern '+ret+' '+name+'('+params+');'

def verify_emitted_types(actual,slots,definitions):
    count=0
    for row in slots:
        provider=row['C_provider']
        if provider is None:continue
        name=row['original_symbol'];expected=definitions[provider]['signature']
        if name not in actual or actual[name]!=expected:
            raise ValueError('generated C prototype/alias differs from actual provider: '+name+' -> '+provider)
        count+=1
    return count

def unique_existing_declaration(name,rows):
    if not rows:return None
    first=rows[0]
    if any(row['signature']!=first['signature']for row in rows[1:]):
        raise ValueError('unrecovered native ASM symbol has incompatible existing C declarations: '+name)
    return first

def verify_native_declarations(actual,expected):
    for name,signature in expected.items():
        if name not in actual or actual[name]!=signature:
            raise ValueError('generated native ASM declaration differs from existing C declaration: '+name)
    return len(expected)

def generate(api_spec,out,profile=None,source_root=None):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    source_root=Path(source_root or flat_sources(ROOT/'firmware-rebuild/src')).resolve()
    rows=[];definitions={};declarations={};records={};by_address={};public={};type_rows=[];public_aliases={};record_by_tu={}
    if profile is not None:
        if profile['source_sha256']!=api_spec['source_sha256']:raise ValueError('API/profile original source hashes differ')
        definitions,declarations,records,type_rows=collect(profile,source_root,out)
        by_address={int(f['start'],16):f['name']for f in profile['functions']}
        if len(by_address)!=len(profile['functions']):raise ValueError('duplicate recovered provider start')
    # Native baseline still shares public C declarations with abi_checks.c.
    # Read this header only; do not collect or compile provider .c files when
    # no C profile is supplied.
    type_headers=profile.get('C_API_type_headers',[])if profile else[]
    public,public_row=public_contracts(source_root,out,type_headers)
    record_by_tu={row['TU']:row['record_types']for row in type_rows}
    record_by_tu[public_row['TU']]=public_row['record_types']
    public_aliases={name:alias for alias in public_row['typedefs']for name,rec in public_row['record_types'].items()
        if not rec['tagged']and name in ['struct '+alias,'union '+alias]}
    selected=selected_API_adapters(profile,api_spec)if profile else{}
    prototypes={};tags=set();native=[];declared_native={}
    for table in api_spec['api_tables']:
        if len(table['entries'])!=table['count']:raise ValueError('API table count differs from entries')
        for index,entry in enumerate(table['entries']):
            if int(entry['offset'],16)!=4*index:raise ValueError('API offset is not its fixed slot index')
            address=int(entry['address'],16);name=entry['symbol'];provider=by_address.get(address)
            slot=int(table['address'],16)+index*4
            if slot in selected:provider=selected[slot]['provider']
            if profile is not None and not provider:
                owner=next((f['name']for f in profile['functions']if int(f['start'],16)<address<int(f['end'],16)),None)
                if owner:raise ValueError('API slot enters recovered C provider interior: '+owner)
            if not address:kind='null slot'
            elif provider:
                signature,used_tags=normalized_signature(definitions[provider]['signature'],records[provider],provider,public_aliases)
                text=prototype(name,signature)
                if name in prototypes:assert prototypes[name]==text,name
                prototypes[name]=text;tags.update(used_tags);kind='actual recovered C provider or address-verified alias'
            else:
                visible=list(declarations.get(name,[]))
                if name in public:visible.append(public[name])
                known=unique_existing_declaration(name,visible)
                if known:
                    signature,used_tags=normalized_signature(known['signature'],record_by_tu[known['TU']],name,public_aliases)
                    prototypes[name]=prototype(name,signature);tags.update(used_tags);declared_native[name]=known['signature']
                    kind='unrecovered native assembly; compatible existing C declaration retained'
                else:native.append(name);kind='unrecovered native assembly; address-only opaque function symbol'
            rows.append({'table':table['id'],'index':index,'offset':entry['offset'],'original_symbol':name,
                'original_address':hex(address),'C_provider':provider,'kind':kind,
                'slot_address':hex(slot),'slot_specific_adapter':selected.get(slot)})
    header=['/* Generated actual C contracts; registry storage is not callable ABI. */',
        '#ifndef NATIVE_RECOVERED_API_PROTOTYPES_H','#define NATIVE_RECOVERED_API_PROTOTYPES_H']
    header+=['#include "native_subsystems.h"']
    header+=['#include \"'+name+'\"'for name in type_headers]
    header += [tag+';'for tag in sorted(tags)]
    header += [prototypes[name]for name in sorted(prototypes)]
    header += ['#endif','']
    (out/'native_recovered_api_prototypes.h').write_text('\n'.join(header))
    c=['/* Function addresses only: NEVER invoke through native_api_address. */',
        '#include "native_recovered_api_prototypes.h"',
        'typedef void (*native_api_address)(void);',
        '_Static_assert(sizeof(native_api_address)==4,"ROM function-address slot");',
        '/* These remaining symbols have no recovered C definition. Their',
        ' * address-only declarations do not assert a callable zero-argument',
        ' * contract. Existing verified public declarations are retained. */']
    c += ['extern void '+name+'(void);'for name in sorted(set(native))]
    for table in api_spec['api_tables']:
        c += [f'__attribute__((used,aligned(4),section(".native_api_{table["id"]}")))',
            f'const native_api_address native_api_{table["id"]}[{table["count"]}]={{']
        c += [' '+('(native_api_address)'+entry['symbol']if int(entry['address'],16)else'0')+
            f', /* {entry["offset"]} */'for entry in table['entries']]
        c += ['};']
    (out/'native_api_tables.c').write_text('\n'.join(c)+'\n')
    validation={'emitted_C_prototypes_actual_AST_verified':0,'actual_C_TUs_forced_header_Werror':0,
        'all_profile_provider_C_declarations_and_symbolic_aliases_checked':profile is not None,
        'complete_records_used_in_extern_signatures_consistent':profile is not None}
    generated_cache=out/'generated-C-types';generated_cache.mkdir(exist_ok=True)
    generated=parse_one(out/'native_api_tables.c',generated_cache,False,[source_root])
    actual={d['name']:d['signature']for d in generated['declarations']}
    validation['existing_native_C_declarations_actual_AST_verified']=verify_native_declarations(actual,declared_native)
    if profile is not None:
        validation['emitted_C_prototypes_actual_AST_verified']=verify_emitted_types(actual,rows,definitions)
        paths=sorted({(source_root/f['source']).resolve()for f in profile['functions']})
        if profile.get('runtime_table')and(source_root/'native_runtime_table.c').exists():paths.append(source_root/'native_runtime_table.c')
        def check(path):
            run=subprocess.run([str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-ffreestanding','-fno-builtin',
                '-Werror','-fsyntax-only','-include',str(out/'native_recovered_api_prototypes.h'),
                '-I',str(source_root),'-I',str(path.parent),str(path)],capture_output=True,text=True)
            if run.returncode:raise ValueError('actual C TU disagrees with API prototypes: '+str(path)+'\n'+run.stderr)
            return path.name
        with concurrent.futures.ThreadPoolExecutor(max_workers=4)as pool:
            validation['forced_header_verified_TUs']=list(pool.map(check,paths))
        validation['actual_C_TUs_forced_header_Werror']=len(paths)
    else:
        # Same public-header surface used by native abi_checks.c, with the
        # generated declarations forced into that TU for a real C check.
        check=out/'native-public-declarations.c'
        run=subprocess.run([str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-ffreestanding','-fno-builtin',
            '-Werror','-fsyntax-only','-include',str(out/'native_recovered_api_prototypes.h'),
            '-I',str(source_root),str(check)],capture_output=True,text=True)
        if run.returncode:raise ValueError('native baseline public C declarations conflict:\n'+run.stderr)
        validation['baseline_public_header_only_compatibility_Werror']=True
        validation['provider_source_AST_collect_count']=0
    report={'status':'GENERATED_TYPED_C_PROVIDERS_AND_EXPLICIT_NATIVE_ASM_BOUNDARIES',
        'public_C_type_headers':type_headers,
        'profile_providers':len(profile['functions'])if profile else 0,'api_slots':len(rows),
        'recovered_C_slots':sum(r['C_provider']is not None for r in rows),
        'recovered_C_alias_slots':sum(r['C_provider']is not None and r['C_provider']!=r['original_symbol']for r in rows),
        'C_prototypes':prototypes,'forward_tags':sorted(tags),'slots':rows,
        'actual_recovered_C_provider_signatures':{name:definitions[name]['signature']for name in sorted({r['C_provider']for r in rows if r['C_provider']})},
        'unrecovered_ASM_with_retained_existing_C_declaration':declared_native,
        'native_variadic_boundary_actual_C_contracts':validate_native_variadic_declarations(profile,declarations)if profile else[],
        'registry_storage_type':'void(*)(void), never called; each value explicitly converted from its declared actual function-pointer type',
        'object_or_assembly_alias_bypass_used':False,
        'typed_ordinary_C_support_contracts':validate_ordinary_C_support_C_types(profile,definitions,type_rows)if profile else[],
        'compiler_implicit_intrinsic_declarations':[dict(row,TU=unit['TU'])for unit in type_rows for row in unit.get('compiler_implicit_intrinsics',[])],
        'types_collected_from_actual_C_definition_AST_not_names_or_machine_widths':profile is not None,
        'C_sources_sha256':{r['TU']:r['source_sha256']for r in type_rows},
        'C_headers_sha256':{p.name:sha(p)for p in source_root.glob('*.h')}if profile else{'native_subsystems.h':sha(source_root/'native_subsystems.h')},
        'generated_header_sha256':sha(out/'native_recovered_api_prototypes.h'),
        'generated_table_source_sha256':sha(out/'native_api_tables.c'),'C_type_self_validation':validation,
        'generator_tools_sha256':{p.name:sha(p)for p in [Path(__file__),Path(__file__).with_name('c_type_introspection.py')]}}
    (out/'API-registry-manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    return report

def generate_for_profile(api_spec,out,profile,default_source_root):
    """Resolve canonical/absolute preview paths without changing caller spec."""
    root=Path(default_source_root).resolve()
    if profile is None:return generate(api_spec,out,None,root)
    normalized=copy.deepcopy(profile)
    for f in normalized['functions']:f['source']=str((root/f['source']).resolve())
    parents={Path(f['source']).parent for f in normalized['functions']}
    source_root=next(iter(parents))if len(parents)==1 else root
    return generate(api_spec,out,normalized,source_root)

def main():
    p=argparse.ArgumentParser();p.add_argument('--api-profile',type=Path,default=ROOT/'firmware-rebuild/profiles/subsystems-9288s.json')
    p.add_argument('--c-profile',type=Path);p.add_argument('--source-root',type=Path,default=flat_sources(ROOT/'firmware-rebuild/src'))
    p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    api=json.loads(a.api_profile.read_text(encoding='utf-8'));profile=json.loads(a.c_profile.read_text())if a.c_profile else None
    result=generate(api,a.out,profile,a.source_root)
    print(json.dumps({k:result[k]for k in ['status','profile_providers','api_slots','recovered_C_slots','recovered_C_alias_slots']},indent=2))

if __name__=='__main__':main()
