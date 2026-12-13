"""Classify22066D8: independent exact void(unsigned*) private callback catalog.

Open22066B0 has a different consumer and signature. Neither catalog can prove
the other. These ten fields must be produced by one typed fixed C data object.
"""
from pathlib import Path
import gzip,hashlib,json,re,struct,subprocess
from c33_assembly import symbols
SOURCE='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
TABLE=0x22066d8
TARGETS=(33917382, 34045458, 33920350, 33922930, 33922070, 33832146, 33915662, 33921210, 33916522, 34046330)
TABLE_SHA='4391e3a826d64acdccfcbeeb55d10ae6b0d94babce5ecce65b28320b75047af1'
CONSUMER=(0x204cb5e,0x204cb84)
CONSUMER_SHA='6fafe2915b64c2854e7275db1b2e913d8d5eeda783839c419b9b66a517cfef36'
SIGNATURE={'return':'void','parameters':['unsigned int *'],'variadic':False,'unspecified_parameters':False}
DISPATCH_SIGNATURE={'return':'unsigned int','parameters':['const char *','unsigned int'],'variadic':False,'unspecified_parameters':False}
sha=lambda b:hashlib.sha256(b).hexdigest()

def classify_consumer_proof(body,base,memory):
    if memory is None or memory.body!=body or memory.base!=base:raise ValueError('Classify requires actual original instruction image')
    first,last=CONSUMER
    if sha(body[first-base:last-base])!=CONSUMER_SHA:raise ValueError('Classify original consumer bytes differ')
    expected={33868638: (33793, ()), 33868640: (42356, ()), 33868642: (26772, ()), 33868644: (5894, ()), 33868646: (35876, ()), 33868648: (7347, (0, 1)), 33868654: (7689, ()), 33868656: (8949, (4355, 1752)), 33868662: (8788, ()), 33868664: (12356, ()), 33868666: (42006, ()), 33868668: (1540, ()), 33868670: (20484, ()), 33868672: (32769, ()), 33868674: (1600, ())}
    flow=memory.trace(first)
    if set(flow['instructions'])!=set(expected):raise ValueError('Classify original15-instruction CFG differs')
    for at,want in expected.items():
        ins=memory.decode(at)
        if(ins.word,ins.ext)!=want:raise ValueError('Classify capture/bound/output predicate differs at '+hex(at))
    guard=memory.decode(0x204cb64);call=memory.decode(0x204cb7c)
    if guard.base!='jrule'or not guard.delayed or guard.target!=0x204cb70:raise ValueError('Classify unsigned9 bound differs')
    # 0604 is CALL, not delayed0704. Output LD.W atCB7E follows the return.
    if call.base!='call'or call.delayed or call.relative:raise ValueError('Classify must normal non-delayed CALL r4')
    return dict(entry=hex(first),end=hex(last),original_CFG_sha256=CONSUMER_SHA,table=hex(TABLE),
        captured_U8_kind_R7=True,maximum_index=9,guard=hex(guard.address),guard_delay='204CB66 shift captured low8 index by2',
        callback_CALL=hex(call.address),callback_delayed=False,argument_R6='actual uninitialized4B word at caller SP',
        result='DWORD loaded204CB7E after callback',callback_result_ignored=True,
        outside_kind0_9='real ClassifyExternalPath(path)',failure_domain='external short read unproduced byte remains OPEN')


def validated_classify_slots(body,base,spec,memory):
    functions={int(f['start'],16):f for f in spec['functions']}
    touches=any(any(int(f['start'],16)<=at<int(f['end'],16)for f in spec['functions'])for at in TARGETS)
    selected=spec.get('ROM_dictionary_classify_method_slots',[])
    if not touches and not selected:return {}
    if spec['source_sha256']!=SOURCE:raise ValueError('Classify original source pin differs')
    raw=body[TABLE-base:TABLE-base+40]
    if len(raw)!=40 or sha(raw)!=TABLE_SHA or struct.unpack('<10I',raw)!=TARGETS:raise ValueError('Classify original ten words differ')
    proof=classify_consumer_proof(body,base,memory);expected=[]
    for index,at in enumerate(TARGETS):
        name='native_dictionary_ClassifyBuiltin'+str(index);f=functions.get(at)
        source='dictionary_classifier_builtin.c'
        if not f or f['name']!=name or int(f['end'],16)!=at+6 or f['source']!=source or f.get('return')!='void'or f.get('cpu_boundary'):
            raise ValueError('Classify requires all ten exact ordinary void/output-word providers')
        value=(0,0,0,0,1,1,0,1,1,1)[index]
        if body[at-base:at-base+6]!=struct.pack('<3H',0x6c04+(value<<4),0x3c64,0x0640):raise ValueError('Classify original complete word-output leaf differs')
        expected.append(dict(address=hex(TABLE+4*index),original_target=hex(at),provider=name,index=index,kind='dictionary_builtin_classify_method'))
    if selected!=expected:raise ValueError('Classify selection must exactly equal all ten fields')
    dispatcher=functions.get(CONSUMER[0],{})
    if dispatcher.get('name')!='native_dictionary_ClassifyPath'or dispatcher.get('source')!='dictionary_classifier.c'or int(dispatcher.get('end','0'),16)!=CONSUMER[1]or dispatcher.get('return')!='unsigned':
        raise ValueError('Classify requires exact restored word-argument dispatcher')
    return {int(row['address'],16):dict(original_target=row['original_target'],table_kind=row['kind'],dictionary_classify_provider=row['provider'],dictionary_classify_index=row['index'],C_signature=SIGNATURE,consumer_proof=proof,evidence='fixed Classify22066D8 and original bounded normal CALL204CB7C; typed C array')for row in expected}

def validate_classify_C_types(spec,slots,source_root,out):
    if not slots:return []
    from c_type_introspection import parse_one
    source_root=Path(source_root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    parsed={n:parse_one(source_root/n,out,False)for n in('dictionary_classifier_builtin.c','dictionary_classifier.c','dictionary_classifier_table.c')}
    definitions={d['name']:d for row in parsed.values()for d in row['declarations']if d['definition']}
    proof=[]
    for at,row in sorted(slots.items()):
        name=row['dictionary_classify_provider'];d=definitions.get(name)
        if not d or d['signature']!=SIGNATURE or d['contains_inline_assembly']or'NakedAttr'in d['attributes']:raise ValueError('Classify actual C provider type/body differs: '+name)
        source='dictionary_classifier_builtin.c'
        proof.append(dict(address=hex(at),provider=name,actual_C_signature=d['signature'],source_sha256=sha((source_root/source).read_bytes())))
    d=definitions.get('native_dictionary_ClassifyPath')
    if not d or d['signature']!=DISPATCH_SIGNATURE or d['contains_inline_assembly']or'NakedAttr'in d['attributes']:raise ValueError('Classify actual C dispatcher signature differs')
    with gzip.open(out/'dictionary_classifier_builtin.AST.json.gz','rt')as stream:leaf_tree=json.load(stream)
    def unwrap(n):
        while n.get('kind')in('ImplicitCastExpr','ParenExpr')and len(n.get('inner',[]))==1:n=n['inner'][0]
        return n
    for index,value in enumerate((0,0,0,0,1,1,0,1,1,1)):
        name='native_dictionary_ClassifyBuiltin'+str(index)
        fn=next(n for n in leaf_tree['inner']if n.get('kind')=='FunctionDecl'and n.get('name')==name and any(x.get('kind')=='CompoundStmt'for x in n.get('inner',[])))
        param=next(n for n in fn['inner']if n.get('kind')=='ParmVarDecl');body_node=next(n for n in fn['inner']if n.get('kind')=='CompoundStmt')
        if len(body_node.get('inner',[]))!=1:raise ValueError('Classify leaf must perform only its exact word output')
        op=body_node['inner'][0]
        if op.get('kind')!='BinaryOperator'or op.get('opcode')!='='or len(op.get('inner',[]))!=2:raise ValueError('Classify leaf output is not one assignment')
        left,right=op['inner'];right=unwrap(right)
        if left.get('kind')!='UnaryOperator'or left.get('opcode')!='*':raise ValueError('Classify output must dereference its real word parameter')
        ref=unwrap(left['inner'][0]).get('referencedDecl',{})
        if ref.get('id')!=param['id']or right.get('kind')!='IntegerLiteral'or right.get('value')!=str(value):raise ValueError('Classify exact0/1 word-output policy differs')
    with gzip.open(out/'dictionary_classifier_table.AST.json.gz','rt')as stream:tree=json.load(stream)
    variables=[n for n in tree.get('inner',[])if n.get('kind')=='VarDecl'and n.get('name')=='native_dictionary_classify_methods'and any(v.get('kind')=='InitListExpr'for v in n.get('inner',[]))]
    if len(variables)!=1:raise ValueError('Classify requires one real C array initializer')
    var=variables[0]
    if var.get('type',{}).get('qualType')!='const native_dictionary_classifier_method[10]':
        # Clang may print typedef-level const on the trailing side; both spell
        # exactly the same declared nominal const array, never a generic proc.
        if var.get('type',{}).get('qualType')!='native_dictionary_classifier_method const[10]':raise ValueError('Classify array must retain exact nominal const proc[10] type')
    fields=next(v for v in var['inner']if v.get('kind')=='InitListExpr').get('inner',[])
    if len(fields)!=10:raise ValueError('Classify requires ten explicit initializer fields')
    names=[]
    for field in fields:
        children=field.get('inner',[])
        if field.get('kind')!='ImplicitCastExpr'or field.get('castKind')!='FunctionToPointerDecay'or len(children)!=1 or children[0].get('kind')!='DeclRefExpr'or children[0].get('referencedDecl',{}).get('kind')!='FunctionDecl':raise ValueError('Classify initializer forbids pointer casts, arithmetic and synthetic values')
        names.append(children[0]['referencedDecl']['name'])
    want=[row['dictionary_classify_provider']for _,row in sorted(slots.items())]
    refs=[r for r in parsed['dictionary_classifier_table.c']['function_references']if r['caller']=='initializer:native_dictionary_classify_methods']
    if names!=want or[r['callee']for r in refs]!=want:raise ValueError('Classify actual initializer order differs')
    # Exact ordinary call type is shared by the header, dispatcher and array.
    return dict(result='PASS_DISTINCT_CLASSIFY_VOID_OUTPUT_WORD_PROVIDERS_AND_TYPED_ARRAY',methods=proof,actual_C_initializer_references=refs,actual_dispatcher_signature=d['signature'],source_sha256=sha((source_root/'dictionary_classifier_table.c').read_bytes()),Classify_is_not_Open_signature=True)

def split_classify_data_source(text,active):
    if not active:return text
    lines=text.splitlines();out=[];found=0;section=None
    pattern=re.compile(r'\s*\.incbin\s+"original-body.bin",\s*(\d+),\s*(\d+)\s*$')
    first=TABLE-0x2000000;last=first+40
    for line in lines:
        if line.startswith('.section '):section=line.split()[1].split(',')[0]
        match=pattern.fullmatch(line)
        if match and int(match[1])<=first and last<=int(match[1])+int(match[2]):
            if section!='.native_rodata_tail_before_count':raise ValueError('Classify table not in exact original tail segment')
            start,size=map(int,match.groups());found+=1
            marker='.section '+section+',"a",@progbits'
            if out[-1]!=marker:raise ValueError('Classify tail source layout changed')
            out[-1]='.section .native_rodata_tail_before_classifier,"a",@progbits'
            out.append(f'.incbin "original-body.bin", {start}, {first-start}')
            out.append('.section .native_rodata_tail_before_count,"a",@progbits')
            out.append(f'.incbin "original-body.bin", {last}, {start+size-last}')
        else:out.append(line)
    if found!=1:raise ValueError('Classify forty bytes must be removed from exactly one source span')
    return '\n'.join(out)+'\n'

def classify_layout(layout,active):
    if not active:return layout
    marker=' .native_rodata_tail_before_count : { *(.native_rodata_tail_before_count) }'
    if layout.count(marker)!=1:raise ValueError('Classify requires exact before-Count40 span')
    return layout.replace(marker,' .native_rodata_tail_before_classifier : { *(.native_rodata_tail_before_classifier) }\n'
        ' ASSERT(. == 0x22066d8, "Classify table start differs")\n'
        ' .cdata_dictionary_classify_methods : { *(.cdata_dictionary_classify_methods) }\n'
        ' ASSERT(SIZEOF(.cdata_dictionary_classify_methods) == 40, "Classify C array size differs")\n'+marker)


def verify_classify_C_table(slots,out,found,rebuilt,base,toolchain):
    if not slots:return None
    out=Path(out);obj=out/'dictionary_classifier_table.o'
    text=subprocess.check_output([str(toolchain/'llvm-readelf.exe'),'--relocations','--wide',str(obj)],text=True)
    if "Relocation section '.rela.cdata_dictionary_classify_methods'"not in text:raise ValueError('Classify initializer lacks its own relocation section')
    relocs=re.findall(r'^([0-9a-fA-F]{8})\s+[0-9a-fA-F]+\s+R_S1C33_32\s+[0-9a-fA-F]+\s+(\w+)\s+\+\s+0\s*$',text,re.M)
    expected=[(4*i,row['dictionary_classify_provider'])for i,(_,row)in enumerate(sorted(slots.items()))]
    if[(int(a,16),n)for a,n in relocs]!=expected:raise ValueError('Classify data object requires exact ten symbolic zero-addend fields')
    if found.get('native_dictionary_classify_methods')!=TABLE:raise ValueError('Classify actual data symbol moved')
    actual=struct.unpack_from('<10I',rebuilt,TABLE-base);want=tuple(found[n]for _,n in expected)
    if actual!=want:raise ValueError('Classify final cells do not reach actual C provider symbols')
    dispatcher=verify_classify_dispatcher_reference(out,toolchain)
    # The table source is compiled separately exactly once; it is excluded from
    # the function-only C module. A duplicate module definition cannot link.
    return dict(result='PASS_ORIGINAL_CLASSIFY40_EMITTED_ONCE_BY_TYPED_C',address=hex(TABLE),bytes=40,object_sha256=sha(obj.read_bytes()),relocations=[dict(offset=hex(a),provider=n,linked_address=hex(found[n]))for a,n in expected],actual_C_dispatcher_reference=dispatcher,old_incbin_Classify_words_not_used=True,Open_and_Configure_contracts_separate=True)

def classify_dispatcher_relocations(path,toolchain):
    """Read the actual selected dispatcher section, never a source-text proxy."""
    text=subprocess.check_output([str(toolchain/'llvm-readelf.exe'),'--relocations','--wide',str(path)],text=True)
    section=re.search(r"Relocation section '\.rela\.c_native_dictionary_ClassifyPath'[^\n]*\n(.*?)(?=\nRelocation section |\Z)",text,re.S)
    if not section:raise ValueError('Classify actual C dispatcher relocation section missing: '+str(path))
    rows=re.findall(r'^([0-9a-fA-F]{8})\s+[0-9a-fA-F]+\s+(R_S1C33_\w+)\s+([0-9a-fA-F]+)\s+(\w+)\s+\+\s+(\d+)\s*$',section[1],re.M)
    expected=[(t,'native_dictionary_ClassifyExternalPath','0')for t in('R_S1C33_REL_H','R_S1C33_REL_M','R_S1C33_REL_L')]+[(t,'native_dictionary_classify_methods','0')for t in('R_S1C33_ABS_H','R_S1C33_ABS_M','R_S1C33_ABS_L')]
    if [(r[1],r[3],r[4])for r in rows]!=expected:
        raise ValueError('Classify actual C dispatcher must reference its typed array through exact zero-addend H/M/L relocations')
    rows=rows[3:] # The external normal branch is a different real C dependency.
    offsets=[int(r[0],16)for r in rows]
    if offsets[1:]!=[offsets[0]+2,offsets[0]+4]:raise ValueError('Classify dispatcher address materialization must be contiguous')
    return [dict(offset=hex(int(o,16)),type=t,symbol_value=hex(int(v,16)),symbol=n,addend=int(a))for o,t,v,n,a in rows]

def verify_classify_dispatcher_reference(out,toolchain):
    out=Path(out);obj=out/'C/dictionary_classifier.o'
    object_rows=classify_dispatcher_relocations(obj,toolchain)
    original_start=symbols(obj,toolchain/'llvm-readelf.exe')['native_dictionary_ClassifyPath']
    original_offsets=[int(r['offset'],16)-original_start for r in object_rows]
    linked=[]
    for elf in(out/'C/C-probe.elf',out/'system-C.elf'):
        rows=classify_dispatcher_relocations(elf,toolchain)
        found=symbols(elf,toolchain/'llvm-readelf.exe')
        if found.get('native_dictionary_classify_methods')!=TABLE or any(int(r['symbol_value'],16)!=TABLE for r in rows):raise ValueError('Classify linked C dispatcher does not resolve to fixed typed Classify table')
        actual_offsets=[int(r['offset'],16)-found['native_dictionary_ClassifyPath']for r in rows]
        if actual_offsets!=original_offsets:raise ValueError('Classify actual object-to-ELF relocation site offsets differ')
        from fixed_c_data_symbols import verify_elf
        ownership=verify_elf(elf,mode='whole'if elf.name=='system-C.elf'else'probe',active_names=['native_dictionary_classify_methods'])
        linked.append(dict(elf=elf.relative_to(out).as_posix(),sha256=sha(elf.read_bytes()),relocations=rows,actual_dispatcher_start=hex(found['native_dictionary_ClassifyPath']),object_relative_sites=[hex(v)for v in actual_offsets],fixed_data_ownership=ownership))
    return dict(result='PASS_ACTUAL_C_DISPATCHER_OBJECT_AND_BOTH_ELFS_EXACT_SITES_REFERENCE_FIXED_CLASSIFY_TABLE',object_sha256=sha(obj.read_bytes()),object_relocations=object_rows,object_function_start=hex(original_start),object_relative_sites=[hex(v)for v in original_offsets],linked=linked)
