"""Configure2206688: independent exact void(unsigned,unsigned char*) private callback catalog.

Open22066B0 and Count2206700 have different consumers and signatures. Neither catalog can prove
the other. These ten fields must be produced by one typed fixed C data object.
"""
from pathlib import Path
from c33_assembly import symbols
import gzip,hashlib,json,re,struct,subprocess
SOURCE='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
TABLE=0x2206688
TARGETS=(33916638, 34044714, 33919606, 33922186, 33921326, 33831402, 33914918, 33920466, 33915778, 34045574)
ENDS=(33917240, 34045316, 33920208, 33922788, 33921928, 33832004, 33915520, 33921068, 33916380, 34046188)
TABLE_SHA='f192b519144db0554f8e78fc661aaccbd1644d1672309ff0be5a04bb85ceaad9'
CONSUMER=(0x204ca8a,0x204cb0a)
CONSUMER_SHA='65001926eb3b83535f9d93382f3d550cd8431a0edbe3b6746948fce606a41bb0'
EXPECTED_CONSUMER={33868426: (512, ()), 33868428: (33793, ()), 33868430: (42356, ()), 33868432: (26772, ()), 33868434: (4371, ()), 33868436: (42368, ()), 33868438: (35876, ()), 33868440: (8949, (4355, 1672)), 33868446: (8788, ()), 33868448: (12356, ()), 33868450: (42007, ()), 33868452: (1796, ()), 33868454: (11782, ()), 33868456: (17412, ()), 33868458: (26628, ()), 33868460: (6700, ()), 33868462: (13552, (4474, 7292)), 33868468: (17412, ()), 33868470: (7719, ()), 33868472: (26640, ()), 33868474: (4389, ()), 33868476: (27652, ()), 33868478: (9460, (4547, 5288)), 33868484: (26628, ()), 33868486: (6669, ()), 33868488: (11782, ()), 33868490: (35878, ()), 33868492: (8710, ()), 33868494: (35894, ()), 33868496: (8948, (4475, 3140)), 33868502: (7484, (8184, 8140)), 33868508: (8774, ()), 33868510: (7695, ()), 33868512: (11782, ()), 33868514: (35878, ()), 33868516: (8710, ()), 33868518: (35894, ()), 33868520: (8949, (4475, 3140)), 33868526: (12535, (4474, 7296)), 33868532: (7477, (8184, 8146)), 33868538: (8790, ()), 33868540: (13552, (4474, 7292)), 33868546: (27668, ()), 33868548: (32769, ()), 33868550: (576, ()), 33868552: (1600, ())}
SIGNATURE={'return':'void','parameters':['unsigned int','unsigned char *'],'variadic':False,'unspecified_parameters':False}
DISPATCH_SIGNATURE={'return':'unsigned int','parameters':['const char *','unsigned int','unsigned int'],'variadic':False,'unspecified_parameters':False}
sha=lambda b:hashlib.sha256(b).hexdigest()

def configure_consumer_proof(body,base,memory):
    if memory is None or memory.body!=body or memory.base!=base:raise ValueError('Configure requires actual original instruction image')
    first,last=CONSUMER
    if sha(body[first-base:last-base])!=CONSUMER_SHA:raise ValueError('Configure complete original consumer bytes differ')
    expected=EXPECTED_CONSUMER
    flow=memory.trace(first)
    if set(flow['instructions'])!=set(expected):raise ValueError('Configure original46-instruction CFG differs')
    for at,want in expected.items():
        ins=memory.decode(at)
        if(ins.word,ins.ext)!=want:raise ValueError('Configure capture/bound/output instruction differs at '+hex(at))
    guard=memory.decode(0x204ca92);call=memory.decode(0x204caa4)
    if guard.base!='jrugt'or not guard.delayed or guard.target!=0x204cab8:raise ValueError('Configure unsigned9 bound differs')
    if call.base!='call'or not call.delayed or call.relative or call.word!=0x0704:raise ValueError('Configure must be delayed CALL r4')
    return dict(entry=hex(first),end=hex(last),original_CFG_sha256=CONSUMER_SHA,
        table=hex(TABLE),captured_U8_kind_R7=True,captured_U8_subsource_R8=True,maximum_index=9,
        guard=hex(guard.address),guard_delay='204CA94 capture low8 subsource in R0',
        callback_CALL=hex(call.address),callback_delayed=True,
        argument_R6='captured canonical low8 subsource at204CAA6 CALL delay',
        argument_R7='actual caller SP byte out-address at204CAA2',callback_result_ignored=True,
        result='LD.UB byte out after callback at204CAA8; zero branch stores global then reloads output byte at204CAB4',
        failure_domain='Supplier must produce byte status; arbitrary alias/callback mutation remains OPEN',
        outside_kind0_9='subsource<=1 activates real external40 record and always returns1; >1 returns0')

def validated_configure_slots(body,base,spec,memory):
    functions={int(f['start'],16):f for f in spec['functions']}
    touches=any(any(int(f['start'],16)<=at<int(f['end'],16)for f in spec['functions'])for at in TARGETS)
    selected=spec.get('ROM_dictionary_configure_method_slots',[])
    if not touches and not selected:return {}
    if spec['source_sha256']!=SOURCE:raise ValueError('Configure original source pin differs')
    raw=body[TABLE-base:TABLE-base+40]
    if len(raw)!=40 or sha(raw)!=TABLE_SHA or struct.unpack('<10I',raw)!=TARGETS:raise ValueError('Configure original ten words differ')
    proof=configure_consumer_proof(body,base,memory);expected=[]
    for index,at in enumerate(TARGETS):
        name='native_dictionary_ConfigureBuiltin'+str(index);f=functions.get(at)
        source='dictionary_configure_methods.c'
        if not f or f['name']!=name or int(f['end'],16)!=ENDS[index] or f['source']!=source or f.get('return')!='void'or f.get('cpu_boundary'):
            raise ValueError('Configure requires all ten exact ordinary void/subsource/output-byte providers')
        expected.append(dict(address=hex(TABLE+4*index),original_target=hex(at),provider=name,index=index,kind='dictionary_builtin_configure_method'))
    if selected!=expected:raise ValueError('Configure selection must exactly equal all ten fields')
    dispatcher=functions.get(CONSUMER[0],{})
    if dispatcher.get('name')!='native_dictionary_ConfigureSource'or dispatcher.get('source')!='dictionary_source_control.c'or int(dispatcher.get('end','0'),16)!=CONSUMER[1]or dispatcher.get('return')!='unsigned':
        raise ValueError('Configure requires exact restored word-argument dispatcher')
    return {int(row['address'],16):dict(original_target=row['original_target'],table_kind=row['kind'],dictionary_configure_provider=row['provider'],dictionary_configure_index=row['index'],C_signature=SIGNATURE,consumer_proof=proof,evidence='fixed Configure2206688 and original bounded delayed CALL204CAA4; typed C array')for row in expected}

def validate_configure_C_types(spec,slots,source_root,out):
    if not slots:return []
    from c_type_introspection import parse_one
    source_root=Path(source_root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    parsed={n:parse_one(source_root/n,out,False)for n in('dictionary_configure_methods.c','dictionary_source_control.c','dictionary_configure_table.c')}
    definitions={d['name']:d for row in parsed.values()for d in row['declarations']if d['definition']}
    proof=[]
    for at,row in sorted(slots.items()):
        name=row['dictionary_configure_provider'];d=definitions.get(name)
        if not d or d['signature']!=SIGNATURE or d['contains_inline_assembly']or'NakedAttr'in d['attributes']:raise ValueError('Configure actual C provider type/body differs: '+name)
        source='dictionary_configure_methods.c'
        proof.append(dict(address=hex(at),provider=name,actual_C_signature=d['signature'],source_sha256=sha((source_root/source).read_bytes())))
    d=definitions.get('native_dictionary_ConfigureSource')
    if not d or d['signature']!=DISPATCH_SIGNATURE or d['contains_inline_assembly']or'NakedAttr'in d['attributes']:raise ValueError('Configure actual C dispatcher signature differs')
    with gzip.open(out/'dictionary_configure_table.AST.json.gz','rt')as stream:tree=json.load(stream)
    variables=[n for n in tree.get('inner',[])if n.get('kind')=='VarDecl'and n.get('name')=='native_dictionary_configure_methods'and any(v.get('kind')=='InitListExpr'for v in n.get('inner',[]))]
    if len(variables)!=1:raise ValueError('Configure requires one real C array initializer')
    var=variables[0]
    if var.get('type',{}).get('qualType')!='const native_dictionary_configure_proc[10]':
        # Clang may print typedef-level const on the trailing side; both spell
        # exactly the same declared nominal const array, never a generic proc.
        if var.get('type',{}).get('qualType')!='native_dictionary_configure_proc const[10]':raise ValueError('Configure array must retain exact nominal const proc[10] type')
    fields=next(v for v in var['inner']if v.get('kind')=='InitListExpr').get('inner',[])
    if len(fields)!=10:raise ValueError('Configure requires ten explicit initializer fields')
    names=[]
    for field in fields:
        children=field.get('inner',[])
        if field.get('kind')!='ImplicitCastExpr'or field.get('castKind')!='FunctionToPointerDecay'or len(children)!=1 or children[0].get('kind')!='DeclRefExpr'or children[0].get('referencedDecl',{}).get('kind')!='FunctionDecl':raise ValueError('Configure initializer forbids pointer casts, arithmetic and synthetic values')
        names.append(children[0]['referencedDecl']['name'])
    want=[row['dictionary_configure_provider']for _,row in sorted(slots.items())]
    refs=[r for r in parsed['dictionary_configure_table.c']['function_references']if r['caller']=='initializer:native_dictionary_configure_methods']
    if names!=want or[r['callee']for r in refs]!=want:raise ValueError('Configure actual initializer order differs')
    # Exact ordinary call type is shared by the header, dispatcher and array.
    return dict(result='PASS_DISTINCT_COUNT_VOID_SUBSOURCE_OUTPUT_BYTE_PROVIDERS_AND_TYPED_ARRAY',methods=proof,actual_C_initializer_references=refs,actual_dispatcher_signature=d['signature'],source_sha256=sha((source_root/'dictionary_configure_table.c').read_bytes()),Configure_is_not_Open_signature=True)

def split_configure_data_source(text,active):
    if not active:return text
    lines=text.splitlines();out=[];found=0;section=None
    pattern=re.compile(r'\s*\.incbin\s+"original-body.bin",\s*(\d+),\s*(\d+)\s*$')
    first=TABLE-0x2000000;last=first+40
    for line in lines:
        if line.startswith('.section '):section=line.split()[1].split(',')[0]
        match=pattern.fullmatch(line)
        if match and int(match[1])<=first and last<=int(match[1])+int(match[2]):
            if section!='.native_rodata_tail_before_dictionary':raise ValueError('Configure table not in exact original tail segment')
            start,size=map(int,match.groups());found+=1
            marker='.section '+section+',"a",@progbits'
            if out[-1]!=marker:raise ValueError('Configure tail source layout changed')
            out[-1]='.section .native_rodata_tail_before_configure,"a",@progbits'
            out.append(f'.incbin "original-body.bin", {start}, {first-start}')
            out.append('.section .native_rodata_tail_before_dictionary,"a",@progbits')
            out.append(f'.incbin "original-body.bin", {last}, {start+size-last}')
        else:out.append(line)
    if found!=1:raise ValueError('Configure forty bytes must be removed from exactly one source span')
    return '\n'.join(out)+'\n'

def configure_layout(layout,active):
    if not active:return layout
    marker=' .native_rodata_tail_before_dictionary : { *(.native_rodata_tail_before_dictionary) }'
    if layout.count(marker)!=1:raise ValueError('Configure requires the Open pre-table original span')
    return layout.replace(marker,' .native_rodata_tail_before_configure : { *(.native_rodata_tail_before_configure) }\n'
        ' ASSERT(. == 0x2206688, "Configure table original start mismatch")\n'
        ' .native_dictionary_configure_methods : { *(.native_dictionary_configure_methods) }\n'
        ' ASSERT(SIZEOF(.native_dictionary_configure_methods) == 40, "Configure typed array size mismatch")\n'+marker)

def verify_configure_C_table(slots,out,found,rebuilt,base,toolchain):
    if not slots:return None
    out=Path(out);obj=out/'dictionary_configure_table.o'
    text=subprocess.check_output([str(toolchain/'llvm-readelf.exe'),'--relocations','--wide',str(obj)],text=True)
    if "Relocation section '.rela.native_dictionary_configure_methods'"not in text:raise ValueError('Configure initializer lacks its own relocation section')
    relocs=re.findall(r'^([0-9a-fA-F]{8})\s+[0-9a-fA-F]+\s+R_S1C33_32\s+[0-9a-fA-F]+\s+(\w+)\s+\+\s+0\s*$',text,re.M)
    expected=[(4*i,row['dictionary_configure_provider'])for i,(_,row)in enumerate(sorted(slots.items()))]
    if[(int(a,16),n)for a,n in relocs]!=expected:raise ValueError('Configure data object requires exact ten symbolic zero-addend fields')
    if found.get('native_dictionary_configure_methods')!=TABLE:raise ValueError('Configure actual data symbol moved')
    actual=struct.unpack_from('<10I',rebuilt,TABLE-base);want=tuple(found[n]for _,n in expected)
    if actual!=want:raise ValueError('Configure final cells do not reach actual C provider symbols')
    dispatcher=verify_configure_dispatcher_reference(out,toolchain)
    # The table source is compiled separately exactly once; it is excluded from
    # the function-only C module. A duplicate module definition cannot link.
    return dict(result='PASS_ORIGINAL_CONFIGURE40_EMITTED_ONCE_BY_TYPED_C',address=hex(TABLE),bytes=40,object_sha256=sha(obj.read_bytes()),relocations=[dict(offset=hex(a),provider=n,linked_address=hex(found[n]))for a,n in expected],actual_C_dispatcher_reference=dispatcher,old_incbin_Configure_words_not_used=True,Open_and_Count_contracts_separate=True)

def configure_dispatcher_relocations(path,toolchain):
    """Read the actual selected dispatcher section, never a source-text proxy."""
    text=subprocess.check_output([str(toolchain/'llvm-readelf.exe'),'--relocations','--wide',str(path)],text=True)
    section=re.search(r"Relocation section '\.rela\.c_native_dictionary_ConfigureSource'[^\n]*\n(.*?)(?=\nRelocation section |\Z)",text,re.S)
    if not section:raise ValueError('Configure actual C dispatcher relocation section missing: '+str(path))
    rows=re.findall(r'^([0-9a-fA-F]{8})\s+[0-9a-fA-F]+\s+(R_S1C33_\w+)\s+([0-9a-fA-F]+)\s+(\w+)\s+\+\s+(\d+)\s*$',section[1],re.M)
    rows=[r for r in rows if r[3]=='native_dictionary_configure_methods']
    if len(rows)!=3 or[(r[1],r[3],r[4])for r in rows]!=[(t,'native_dictionary_configure_methods','0')for t in('R_S1C33_ABS_H','R_S1C33_ABS_M','R_S1C33_ABS_L')]:
        raise ValueError('Configure actual C dispatcher must reference its typed array through exact zero-addend H/M/L relocations')
    offsets=[int(r[0],16)for r in rows]
    if offsets[1:]!=[offsets[0]+2,offsets[0]+4]:raise ValueError('Configure dispatcher address materialization must be contiguous')
    return [dict(offset=hex(int(o,16)),type=t,symbol_value=hex(int(v,16)),symbol=n,addend=int(a))for o,t,v,n,a in rows]

def verify_configure_dispatcher_reference(out,toolchain):
    out=Path(out);obj=out/'C/dictionary_source_control.o'
    object_rows=configure_dispatcher_relocations(obj,toolchain)
    original_start=symbols(obj,toolchain/'llvm-readelf.exe')['native_dictionary_ConfigureSource']
    original_offsets=[int(r['offset'],16)-original_start for r in object_rows]
    linked=[]
    for elf in(out/'C/C-probe.elf',out/'system-C.elf'):
        rows=configure_dispatcher_relocations(elf,toolchain)
        found=symbols(elf,toolchain/'llvm-readelf.exe')
        if found.get('native_dictionary_configure_methods')!=TABLE or any(int(r['symbol_value'],16)!=TABLE for r in rows):raise ValueError('Configure linked dispatcher fixed typed table differs')
        actual_offsets=[int(r['offset'],16)-found['native_dictionary_ConfigureSource']for r in rows]
        if actual_offsets!=original_offsets:raise ValueError('Configure actual object-to-ELF relocation site offsets differ')
        if elf.name=='system-C.elf':
            table_symbols=subprocess.check_output([str(toolchain/'llvm-readelf.exe'),'--symbols','--wide',str(elf)],text=True)
            actual=re.findall(r'^\s*\d+:\s+02206688\s+40\s+OBJECT\s+GLOBAL\s+DEFAULT\s+\d+\s+native_dictionary_configure_methods\s*$',table_symbols,re.M)
            if len(actual)!=1:raise ValueError('Configure actual whole ELF must define one OBJECT40 at original table')
        linked.append(dict(elf=elf.relative_to(out).as_posix(),sha256=sha(elf.read_bytes()),relocations=rows,actual_dispatcher_start=hex(found['native_dictionary_ConfigureSource']),object_relative_sites=[hex(v)for v in actual_offsets]))
    return dict(result='PASS_ACTUAL_C_DISPATCHER_OBJECT_AND_BOTH_ELFS_EXACT_SITES_REFERENCE_FIXED_CONFIGURE_TABLE',object_sha256=sha(obj.read_bytes()),object_relocations=object_rows,object_function_start=hex(original_start),object_relative_sites=[hex(v)for v in original_offsets],linked=linked)
