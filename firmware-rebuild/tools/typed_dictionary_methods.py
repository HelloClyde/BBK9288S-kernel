"""Fixed original dictionary table/consumer, emitted as exact typed C data.

The table catalog is independent of selected providers. No equal-valued ROM
word, generic erased CALL type or rewritten result creates provenance.
"""
from pathlib import Path
import gzip,hashlib,json,re,struct,subprocess
SOURCE='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
TABLE=0x22066b0
TARGETS=(0x2058938,0x2077d84,0x20594d0,0x2059ee4,0x2059b88,0x2043c44,0x2058280,0x205982c,0x20585dc,0x20780ec)
TABLE_SHA='0e2b735bfd0c4a5b9eec60c0d86017bc3e4cd4d918f555bae6cc282f117bcaeb'
CONSUMER=(0x204cb0a,0x204cb5e)
CONSUMER_SHA='42b647e595b16a09d2ae256de44f2730b72960bfc6cb2673757d1d62e1173797'
SIGNATURE={'return':'unsigned char','parameters':['int','unsigned char *'],'variadic':False,'unspecified_parameters':False}
sha=lambda b:hashlib.sha256(b).hexdigest()

def consumer_proof(body,base,memory):
    if memory is None or memory.body!=body or memory.base!=base:raise ValueError('dictionary table requires actual original instruction image')
    first,last=CONSUMER
    if sha(body[first-base:last-base])!=CONSUMER_SHA:raise ValueError('dictionary consumer bytes differ')
    expected={0x204cb0a:(0x8401,()),0x204cb0c:(0x2e65,()),0x204cb0e:(0xa584,()),
              0x204cb10:(0x6894,()),0x204cb12:(0x1118,()),0x204cb14:(0x2e76,()),
              0x204cb16:(0x8c24,()),0x204cb18:(0x22f6,(4355,1712)),
              0x204cb1e:(0x2264,()),0x204cb20:(0x3044,()),0x204cb22:(0xa417,()),
              0x204cb24:(0x0704,()),0x204cb26:(0x2e56,()),0x204cb28:(0x34f4,(4547,5268)),
              0x204cb36:(0x4404,()),0x204cb38:(0x34f4,(4547,5019))}
    for pc,want in expected.items():
        ins=memory.decode(pc)
        if(ins.word,ins.ext)!=want:raise ValueError('dictionary bound/CALL argument/output proof differs at '+hex(pc))
    guard=memory.decode(0x204cb12);call=memory.decode(0x204cb24)
    if guard.base!='jrugt'or not guard.delayed or guard.target!=0x204cb42:raise ValueError('dictionary unsigned9 guard differs')
    if call.base!='call'or not call.delayed or call.relative:raise ValueError('dictionary must normal delayed CALL r4')
    return dict(entry=hex(first),end=hex(last),original_CFG_bytes_sha256=CONSUMER_SHA,
                table=hex(TABLE),captured_U8_kind_R8=True,maximum_index=9,guard=hex(guard.address),
                callback_CALL=hex(call.address),argument_R6='original HWND preserved in R5',
                argument_R7='one-byte output in actual four-byte SP scratch',
                result='low U8 status; success reads one output byte',
                no_asynchronous_index_reload=True,actual_native_predicates_verified=True)

def validated_dictionary_slots(body,base,spec,memory):
    functions={int(f['start'],16):f for f in spec['functions']}
    touches=any(any(int(f['start'],16)<=at<int(f['end'],16)for f in spec['functions'])for at in TARGETS)
    selected=spec.get('ROM_dictionary_method_slots',[])
    if not touches and not selected:return {}
    if spec['source_sha256']!=SOURCE:raise ValueError('dictionary source pin differs')
    raw=body[TABLE-base:TABLE-base+40]
    if len(raw)!=40 or sha(raw)!=TABLE_SHA or struct.unpack('<10I',raw)!=TARGETS:raise ValueError('dictionary original pointer table differs')
    proof=consumer_proof(body,base,memory)
    expected=[]
    for i,at in enumerate(TARGETS):
        name='native_dictionary_OpenBuiltin'+str(i);f=functions.get(at)
        if not f or f['name']!=name or int(f['end'],16)!=at+58 or f['source']!='dictionary_open_methods.c' or f.get('return')!='unsigned char' or f.get('cpu_boundary'):
            raise ValueError('dictionary C table requires all ten exact ordinary providers')
        expected.append(dict(address=hex(TABLE+4*i),original_target=hex(at),provider=name,index=i,kind='dictionary_builtin_open_method'))
    if selected!=expected:raise ValueError('dictionary selection must equal all ten exact typed table fields')
    if functions.get(CONSUMER[0],{}).get('name')!='native_dictionary_OpenSource':raise ValueError('typed table must use restored ordinary C dispatcher')
    return {int(row['address'],16):dict(original_target=row['original_target'],table_kind=row['kind'],dictionary_method_provider=row['provider'],dictionary_method_index=row['index'],C_signature=SIGNATURE,consumer_proof=proof,evidence='fixed source table22066B0 and actual bounded delayed CALL204CB24; typed C array')for row in expected}

def validate_dictionary_C_types(spec,slots,source_root,out):
    if not slots:return []
    from c_type_introspection import parse_one
    out=Path(out);out.mkdir(parents=True,exist_ok=True);source_root=Path(source_root)
    parsed=parse_one(source_root/'dictionary_open_methods.c',out,False)
    definitions={d['name']:d for d in parsed['declarations']if d['definition']}
    rows=[]
    for at,row in sorted(slots.items()):
        name=row['dictionary_method_provider'];d=definitions[name]
        if d['signature']!=SIGNATURE or d['contains_inline_assembly']or'NakedAttr'in d['attributes']:raise ValueError('dictionary actual provider type/body differs')
        rows.append(dict(address=hex(at),provider=name,actual_C_signature=d['signature'],source_sha256=sha((source_root/'dictionary_open_methods.c').read_bytes())))
    table=parse_one(source_root/'dictionary_method_table.c',out,False)
    dispatcher=parse_one(source_root/'dictionary_source_dispatch.c',out,False)
    definition=next(d for d in dispatcher['declarations']if d['name']=='native_dictionary_OpenSource'and d['definition'])
    if definition['signature']!={'return':'unsigned char','parameters':['int','const char *','unsigned char'],'variadic':False,'unspecified_parameters':False}or definition['contains_inline_assembly']or'NakedAttr'in definition['attributes']:
        raise ValueError('dictionary actual C dispatcher contract differs')
    with gzip.open(out/'dictionary_method_table.AST.json.gz','rt')as stream:ast=json.load(stream)
    variables=[n for n in ast.get('inner',[])if n.get('kind')=='VarDecl'and n.get('name')=='native_dictionary_open_methods'and any(c.get('kind')=='InitListExpr'for c in n.get('inner',[]))]
    if len(variables)!=1:raise ValueError('dictionary requires one actual C array initializer')
    initializers=[c for c in variables[0]['inner']if c.get('kind')=='InitListExpr']
    fields=initializers[0].get('inner',[])
    if len(fields)!=10:raise ValueError('dictionary C array must have ten explicit typed fields')
    for field in fields:
        children=field.get('inner',[])
        if(field.get('kind')!='ImplicitCastExpr'or field.get('castKind')!='FunctionToPointerDecay'or
           len(children)!=1 or children[0].get('kind')!='DeclRefExpr'or children[0].get('referencedDecl',{}).get('kind')!='FunctionDecl'):
            raise ValueError('dictionary initializer forbids erased casts, arithmetic and synthetic pointer values')
    references=[r for r in table['function_references']if r['caller']=='initializer:native_dictionary_open_methods']
    if[r['callee']for r in references]!=[r['dictionary_method_provider']for _,r in sorted(slots.items())]:raise ValueError('C dictionary initializer is not exact ordered methods')
    # The same header is consumed by array initializer, dispatcher and methods.
    # Clang diagnoses incompatible pointer initializers without any cast.
    return dict(result='PASS_ACTUAL_TYPED_C_METHODS_AND_ARRAY_REFERENCES',methods=rows,actual_C_initializer_references=references,
        actual_C_dispatcher_signature=definition['signature'],source_sha256=sha((source_root/'dictionary_method_table.c').read_bytes()))

def split_dictionary_data_source(text,active):
    if not active:return text
    lines=text.splitlines();result=[];found=0;section=None
    pattern=re.compile(r'\s*\.incbin\s+"original-body.bin",\s*(\d+),\s*(\d+)\s*$')
    first=TABLE-0x2000000;last=first+40
    for line in lines:
        if line.startswith('.section '):section=line.split()[1].split(',')[0]
        m=pattern.fullmatch(line)
        if m and int(m[1])<=first and last<=int(m[1])+int(m[2]):
            if section!='.native_rodata_tail':raise ValueError('dictionary C table is not in fixed original rodata tail')
            start,size=map(int,m.groups());found+=1
            if result[-1]!='.section .native_rodata_tail,"a",@progbits':raise ValueError('dictionary tail source layout changed')
            result[-1]='.section .native_rodata_tail_before_dictionary,"a",@progbits'
            result.append(f'.incbin "original-body.bin", {start}, {first-start}')
            result.append('.section .native_rodata_tail_after_dictionary,"a",@progbits')
            result.append(f'.incbin "original-body.bin", {last}, {start+size-last}')
        else:result.append(line)
    if found!=1:raise ValueError('dictionary source table must be removed from exactly one incbin')
    return '\n'.join(result)+'\n'

def dictionary_layout(layout,active):
    if not active:return layout
    marker=' .native_rodata_tail : { *(.native_rodata_tail) }'
    if layout.count(marker)!=1:raise ValueError('dictionary original data layout marker differs')
    return layout.replace(marker,' .native_rodata_tail_before_dictionary : { *(.native_rodata_tail_before_dictionary) }\n'
         ' ASSERT(. == 0x22066b0, "dictionary table start mismatch")\n'
         ' .native_dictionary_open_methods : { *(.native_dictionary_open_methods) }\n'
         ' ASSERT(SIZEOF(.native_dictionary_open_methods) == 40, "dictionary C array size mismatch")\n'
         ' .native_rodata_tail_after_dictionary : { *(.native_rodata_tail_after_dictionary) }')

def verify_dictionary_C_table(slots,out,found,rebuilt,base,toolchain):
    if not slots:return None
    out=Path(out);obj=out/'dictionary_method_table.o'
    text=subprocess.check_output([str(toolchain/'llvm-readelf.exe'),'--relocations','--wide',str(obj)],text=True)
    if"Relocation section '.rela.native_dictionary_open_methods'"not in text:raise ValueError('dictionary C array has no own relocation section')
    reloc=re.findall(r'^([0-9a-fA-F]{8})\s+[0-9a-fA-F]+\s+R_S1C33_32\s+[0-9a-fA-F]+\s+(\w+)\s+\+\s+0\s*$',text,re.M)
    expected=[(4*i,row['dictionary_method_provider'])for i,(_,row)in enumerate(sorted(slots.items()))]
    if[(int(a,16),n)for a,n in reloc]!=expected:raise ValueError('dictionary C array object does not contain ten exact symbolic fields')
    if found.get('native_dictionary_open_methods')!=TABLE:raise ValueError('dictionary actual C array symbol moved from original address')
    actual=struct.unpack_from('<10I',rebuilt,TABLE-base)
    want=tuple(found[name]for _,name in expected)
    if actual!=want:raise ValueError('dictionary linked C array field does not reach actual provider')
    return dict(result='PASS_ORIGINAL_40B_TABLE_EMITTED_BY_TYPED_C',address=hex(TABLE),bytes=40,object_sha256=sha(obj.read_bytes()),relocations=[dict(offset=hex(a),provider=n,linked_address=hex(found[n]))for a,n in expected],table_C_calls_not_erased=True,old_incbin_table_bytes_not_used=True)
