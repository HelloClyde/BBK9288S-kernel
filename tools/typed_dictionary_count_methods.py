"""Count2206700: independent exact void(unsigned*) private callback catalog.

Open22066B0 has a different consumer and signature. Neither catalog can prove
the other. These ten fields must be produced by one typed fixed C data object.
"""
from pathlib import Path
import gzip,hashlib,json,re,struct,subprocess
SOURCE='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
TABLE=0x2206700
TARGETS=(0x2058972,0x2077dbe,0x205950a,0x2059f1e,0x2059bc2,0x2043c7e,0x20582ba,0x2059866,0x2058616,0x2078126)
TABLE_SHA='0d509f32e445c6205400742ecb4e9640d9a1c54362ae81906af1ec63605a71da'
CONSUMER=(0x204cb9c,0x204cbc2)
CONSUMER_SHA='b5c9c88dc2d51d35f26f67c7e1d789303a0aa0290308faa5cdac6ac906f2cd1e'
SIGNATURE={'return':'void','parameters':['unsigned int *'],'variadic':False,'unspecified_parameters':False}
DISPATCH_SIGNATURE={'return':'unsigned int','parameters':['unsigned int'],'variadic':False,'unspecified_parameters':False}
sha=lambda b:hashlib.sha256(b).hexdigest()

def count_consumer_proof(body,base,memory):
    if memory is None or memory.body!=body or memory.base!=base:raise ValueError('Count requires actual original instruction image')
    first,last=CONSUMER
    if sha(body[first-base:last-base])!=CONSUMER_SHA:raise ValueError('Count original consumer bytes differ')
    expected={0x204cb9c:(0x8401,()),0x204cb9e:(0xa564,()),0x204cba0:(0x6894,()),
        0x204cba2:(0x1706,()),0x204cba4:(0x8c24,()),0x204cba6:(0x30f4,(4475,3164)),
        0x204cbac:(0x1e09,()),0x204cbae:(0x22f5,(4355,1792)),0x204cbb4:(0x2254,()),
        0x204cbb6:(0x3044,()),0x204cbb8:(0xa416,()),0x204cbba:(0x0604,()),
        0x204cbbc:(0x5004,()),0x204cbbe:(0x8001,()),0x204cbc0:(0x0640,())}
    flow=memory.trace(first)
    if set(flow['instructions'])!=set(expected):raise ValueError('Count original15-instruction CFG differs')
    for at,want in expected.items():
        ins=memory.decode(at)
        if(ins.word,ins.ext)!=want:raise ValueError('Count capture/bound/output predicate differs at '+hex(at))
    guard=memory.decode(0x204cba2);call=memory.decode(0x204cbba)
    if guard.base!='jrule'or not guard.delayed or guard.target!=0x204cbae:raise ValueError('Count unsigned9 bound differs')
    # 0604 is CALL, not delayed0704. Output LD.W atCBBC follows the return.
    if call.base!='call'or call.delayed or call.relative:raise ValueError('Count must normal non-delayed CALL r4')
    return dict(entry=hex(first),end=hex(last),original_CFG_sha256=CONSUMER_SHA,
        table=hex(TABLE),captured_U8_kind_R6=True,maximum_index=9,guard=hex(guard.address),
        guard_delay='204CBA4 shift captured index by2',callback_CALL=hex(call.address),callback_delayed=False,
        argument_R6='actual uninitialized4B output at caller SP, set before CALL at204CBB8',
        callback_result_ignored=True,result='DWORD output loaded at204CBBC after callback returns',
        failure_domain='A supplier with no output producer leaves result indeterminate; no zero fallback',
        outside_kind0_9='volatileDWORD22F6C5C; no table read',asynchronous_index_reload=False)

def validated_count_slots(body,base,spec,memory):
    functions={int(f['start'],16):f for f in spec['functions']}
    touches=any(any(int(f['start'],16)<=at<int(f['end'],16)for f in spec['functions'])for at in TARGETS)
    selected=spec.get('ROM_dictionary_count_method_slots',[])
    if not touches and not selected:return {}
    if spec['source_sha256']!=SOURCE:raise ValueError('Count original source pin differs')
    raw=body[TABLE-base:TABLE-base+40]
    if len(raw)!=40 or sha(raw)!=TABLE_SHA or struct.unpack('<10I',raw)!=TARGETS:raise ValueError('Count original ten words differ')
    proof=count_consumer_proof(body,base,memory);expected=[]
    for index,at in enumerate(TARGETS):
        name='native_dictionary_CountBuiltin'+str(index);f=functions.get(at)
        source='dictionary_count_methods.c'if index<4 else'dictionary_count_remainder.c'
        if not f or f['name']!=name or int(f['end'],16)!=at+84 or f['source']!=source or f.get('return')!='void'or f.get('cpu_boundary'):
            raise ValueError('Count requires all ten exact ordinary void/output-word providers')
        expected.append(dict(address=hex(TABLE+4*index),original_target=hex(at),provider=name,index=index,kind='dictionary_builtin_count_method'))
    if selected!=expected:raise ValueError('Count selection must exactly equal all ten fields')
    dispatcher=functions.get(CONSUMER[0],{})
    if dispatcher.get('name')!='native_dictionary_SourceCount'or dispatcher.get('source')!='dictionary_count_remainder.c'or int(dispatcher.get('end','0'),16)!=CONSUMER[1]or dispatcher.get('return')!='unsigned':
        raise ValueError('Count requires exact restored word-argument dispatcher')
    return {int(row['address'],16):dict(original_target=row['original_target'],table_kind=row['kind'],dictionary_count_provider=row['provider'],dictionary_count_index=row['index'],C_signature=SIGNATURE,consumer_proof=proof,evidence='fixed Count2206700 and original bounded normal CALL204CBBA; typed C array')for row in expected}

def validate_count_C_types(spec,slots,source_root,out):
    if not slots:return []
    from c_type_introspection import parse_one
    source_root=Path(source_root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    parsed={n:parse_one(source_root/n,out,False)for n in('dictionary_count_methods.c','dictionary_count_remainder.c','dictionary_count_table.c')}
    definitions={d['name']:d for row in parsed.values()for d in row['declarations']if d['definition']}
    proof=[]
    for at,row in sorted(slots.items()):
        name=row['dictionary_count_provider'];d=definitions.get(name)
        if not d or d['signature']!=SIGNATURE or d['contains_inline_assembly']or'NakedAttr'in d['attributes']:raise ValueError('Count actual C provider type/body differs: '+name)
        source='dictionary_count_methods.c'if row['dictionary_count_index']<4 else'dictionary_count_remainder.c'
        proof.append(dict(address=hex(at),provider=name,actual_C_signature=d['signature'],source_sha256=sha((source_root/source).read_bytes())))
    d=definitions.get('native_dictionary_SourceCount')
    if not d or d['signature']!=DISPATCH_SIGNATURE or d['contains_inline_assembly']or'NakedAttr'in d['attributes']:raise ValueError('Count actual C dispatcher signature differs')
    with gzip.open(out/'dictionary_count_table.AST.json.gz','rt')as stream:tree=json.load(stream)
    variables=[n for n in tree.get('inner',[])if n.get('kind')=='VarDecl'and n.get('name')=='native_dictionary_count_methods'and any(v.get('kind')=='InitListExpr'for v in n.get('inner',[]))]
    if len(variables)!=1:raise ValueError('Count requires one real C array initializer')
    var=variables[0]
    if var.get('type',{}).get('qualType')!='const native_dictionary_count_proc[10]':
        # Clang may print typedef-level const on the trailing side; both spell
        # exactly the same declared nominal const array, never a generic proc.
        if var.get('type',{}).get('qualType')!='native_dictionary_count_proc const[10]':raise ValueError('Count array must retain exact nominal const proc[10] type')
    fields=next(v for v in var['inner']if v.get('kind')=='InitListExpr').get('inner',[])
    if len(fields)!=10:raise ValueError('Count requires ten explicit initializer fields')
    names=[]
    for field in fields:
        children=field.get('inner',[])
        if field.get('kind')!='ImplicitCastExpr'or field.get('castKind')!='FunctionToPointerDecay'or len(children)!=1 or children[0].get('kind')!='DeclRefExpr'or children[0].get('referencedDecl',{}).get('kind')!='FunctionDecl':raise ValueError('Count initializer forbids pointer casts, arithmetic and synthetic values')
        names.append(children[0]['referencedDecl']['name'])
    want=[row['dictionary_count_provider']for _,row in sorted(slots.items())]
    refs=[r for r in parsed['dictionary_count_table.c']['function_references']if r['caller']=='initializer:native_dictionary_count_methods']
    if names!=want or[r['callee']for r in refs]!=want:raise ValueError('Count actual initializer order differs')
    # Exact ordinary call type is shared by the header, dispatcher and array.
    return dict(result='PASS_DISTINCT_COUNT_VOID_OUTPUT_WORD_PROVIDERS_AND_TYPED_ARRAY',methods=proof,actual_C_initializer_references=refs,actual_dispatcher_signature=d['signature'],source_sha256=sha((source_root/'dictionary_count_table.c').read_bytes()),Count_is_not_Open_signature=True)

def split_count_data_source(text,active):
    if not active:return text
    lines=text.splitlines();out=[];found=0;section=None
    pattern=re.compile(r'\s*\.incbin\s+"original-body.bin",\s*(\d+),\s*(\d+)\s*$')
    first=TABLE-0x2000000;last=first+40
    for line in lines:
        if line.startswith('.section '):section=line.split()[1].split(',')[0]
        match=pattern.fullmatch(line)
        if match and int(match[1])<=first and last<=int(match[1])+int(match[2]):
            if section not in('.native_rodata_tail','.native_rodata_tail_after_dictionary'):raise ValueError('Count table not in exact original tail segment')
            start,size=map(int,match.groups());found+=1
            marker='.section '+section+',"a",@progbits'
            if out[-1]!=marker:raise ValueError('Count tail source layout changed')
            out[-1]='.section .native_rodata_tail_before_count,"a",@progbits'
            out.append(f'.incbin "original-body.bin", {start}, {first-start}')
            out.append('.section .native_rodata_tail_after_count,"a",@progbits')
            out.append(f'.incbin "original-body.bin", {last}, {start+size-last}')
        else:out.append(line)
    if found!=1:raise ValueError('Count forty bytes must be removed from exactly one source span')
    return '\n'.join(out)+'\n'

def count_layout(layout,active):
    if not active:return layout
    candidates=(' .native_rodata_tail_after_dictionary : { *(.native_rodata_tail_after_dictionary) }',' .native_rodata_tail : { *(.native_rodata_tail) }')
    markers=[m for m in candidates if m in layout]
    if len(markers)!=1 or layout.count(markers[0])!=1:raise ValueError('Count tail linker marker differs')
    return layout.replace(markers[0],' .native_rodata_tail_before_count : { *(.native_rodata_tail_before_count) }\n'
        ' ASSERT(. == 0x2206700, "Count table original start mismatch")\n'
        ' .native_dictionary_count_methods : { *(.native_dictionary_count_methods) }\n'
        ' ASSERT(SIZEOF(.native_dictionary_count_methods) == 40, "Count typed array size mismatch")\n'
        ' .native_rodata_tail_after_count : { *(.native_rodata_tail_after_count) }')

def verify_count_C_table(slots,out,found,rebuilt,base,toolchain):
    if not slots:return None
    out=Path(out);obj=out/'dictionary_count_table.o'
    text=subprocess.check_output([str(toolchain/'llvm-readelf.exe'),'--relocations','--wide',str(obj)],text=True)
    if "Relocation section '.rela.native_dictionary_count_methods'"not in text:raise ValueError('Count initializer lacks its own relocation section')
    relocs=re.findall(r'^([0-9a-fA-F]{8})\s+[0-9a-fA-F]+\s+R_S1C33_32\s+[0-9a-fA-F]+\s+(\w+)\s+\+\s+0\s*$',text,re.M)
    expected=[(4*i,row['dictionary_count_provider'])for i,(_,row)in enumerate(sorted(slots.items()))]
    if[(int(a,16),n)for a,n in relocs]!=expected:raise ValueError('Count data object requires exact ten symbolic zero-addend fields')
    if found.get('native_dictionary_count_methods')!=TABLE:raise ValueError('Count actual data symbol moved')
    actual=struct.unpack_from('<10I',rebuilt,TABLE-base);want=tuple(found[n]for _,n in expected)
    if actual!=want:raise ValueError('Count final cells do not reach actual C provider symbols')
    dispatcher=verify_count_dispatcher_reference(out,toolchain)
    # The table source is compiled separately exactly once; it is excluded from
    # the function-only C module. A duplicate module definition cannot link.
    return dict(result='PASS_ORIGINAL_COUNT40_EMITTED_ONCE_BY_TYPED_C',address=hex(TABLE),bytes=40,object_sha256=sha(obj.read_bytes()),relocations=[dict(offset=hex(a),provider=n,linked_address=hex(found[n]))for a,n in expected],actual_C_dispatcher_reference=dispatcher,old_incbin_Count_words_not_used=True,Open_and_Configure_contracts_separate=True)

def count_dispatcher_relocations(path,toolchain):
    """Read the actual selected dispatcher section, never a source-text proxy."""
    text=subprocess.check_output([str(toolchain/'llvm-readelf.exe'),'--relocations','--wide',str(path)],text=True)
    section=re.search(r"Relocation section '\.rela\.c_native_dictionary_SourceCount'[^\n]*\n(.*?)(?=\nRelocation section |\Z)",text,re.S)
    if not section:raise ValueError('Count actual C dispatcher relocation section missing: '+str(path))
    rows=re.findall(r'^([0-9a-fA-F]{8})\s+[0-9a-fA-F]+\s+(R_S1C33_\w+)\s+([0-9a-fA-F]+)\s+(\w+)\s+\+\s+(\d+)\s*$',section[1],re.M)
    if len(rows)!=3 or[(r[1],r[3],r[4])for r in rows]!=[(t,'native_dictionary_count_methods','0')for t in('R_S1C33_ABS_H','R_S1C33_ABS_M','R_S1C33_ABS_L')]:
        raise ValueError('Count actual C dispatcher must reference its typed array through exact zero-addend H/M/L relocations')
    offsets=[int(r[0],16)for r in rows]
    if offsets[1:]!=[offsets[0]+2,offsets[0]+4]:raise ValueError('Count dispatcher address materialization must be contiguous')
    return [dict(offset=hex(int(o,16)),type=t,symbol_value=hex(int(v,16)),symbol=n,addend=int(a))for o,t,v,n,a in rows]

def verify_count_dispatcher_reference(out,toolchain):
    out=Path(out);obj=out/'C/dictionary_count_remainder.o'
    object_rows=count_dispatcher_relocations(obj,toolchain)
    linked=[]
    for elf in(out/'C/C-probe.elf',out/'system-C.elf'):
        rows=count_dispatcher_relocations(elf,toolchain)
        if any(int(r['symbol_value'],16)!=TABLE for r in rows):raise ValueError('Count linked C dispatcher does not resolve to fixed typed Count table')
        # RELA offsets change from section-relative in .o to linked absolute.
        # The same three real relocation sites must retain their relative gaps.
        if [int(r['offset'],16)-int(rows[0]['offset'],16)for r in rows]!=[int(r['offset'],16)-int(object_rows[0]['offset'],16)for r in object_rows]:raise ValueError('Count linked dispatcher relocation sites differ')
        linked.append(dict(elf=elf.relative_to(out).as_posix(),sha256=sha(elf.read_bytes()),relocations=rows))
    return dict(result='PASS_ACTUAL_C_DISPATCHER_OBJECT_AND_BOTH_LINKED_ELFS_REFERENCE_FIXED_COUNT_TABLE',object_sha256=sha(obj.read_bytes()),object_relocations=object_rows,linked=linked)
