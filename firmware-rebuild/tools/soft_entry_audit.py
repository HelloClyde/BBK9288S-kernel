"""Reject any change to the split arithmetic register bridge.

For entries with a register bridge, the public symbol is four bytes. Its only legal continuation is a
local 36- or 38-byte register transfer in the same section. Neither is an ordinary
C ABI function. Keep the existing instruction and stack
proofs and check the producer of each instruction independently.
"""
from pathlib import Path
import hashlib,re,subprocess

def need(value,reason):
    if not value:raise ValueError('arithmetic bridge: '+reason)

SIGNED={'native_runtime_map_divide','native_runtime_signed_remainder'}
UNSIGNED={'native_runtime_signed_divide','native_runtime_unsigned_remainder'}
INTEGER=SIGNED|UNSIGNED

def part(name):
    return ('int_transfer_' if name in INTEGER else 'sf_transfer_')+name

# Ordinary C negations use R4 or R4:R5 as their only scratch words.
# The hashes pin code emitted by the target compiler. Logical XOR must
# set the flags at return. No save frame or out-of-line helper is allowed.
NEGATE={
    'native_soft_double_neg':('sf_u64',12,'63848b57f6e6ce85b4449c94eae7b688b2f4d1891ea84d9541d19c9aa5e05743'),
    'native_soft_float_neg':('sf_u32',10,'b436ab7725084a68e33f6d05008f8dafb21d274190c74dff874322ec2a00a5fe')}

def leaf_signature(f):
    kind=NEGATE[f['name']][0]
    return ('cpu_boundary' not in f and f['source']=='runtime_soft_arithmetic.c'
            and f['C_entry_return_type']==kind and f['C_entry_parameters']=='('+kind+' value)'
            and f['return']==('unsigned' if kind=='sf_u32' else 'unsigned long long'))

def verify_leaf(name,code):
    _,size,digest=NEGATE[name]
    need(len(code)==size and hashlib.sha256(code).hexdigest()==digest,'negate leaf instructions '+name)
    return digest

def verify_leaf_sections(leaves,path):
    from elftools.elf.elffile import ELFFile
    with open(path,'rb')as stream:
        elf=ELFFile(stream)
        for f in leaves:
            name=f['name']
            need(leaf_signature(f),'negate leaf ABI '+name)
            section=elf.get_section_by_name('.c_'+name)
            need(section is not None and elf.get_section_by_name('.c_body_'+name) is None,
                 'negate leaf extent '+name)
            verify_leaf(name,section.data())

def verify_leaf_source(f,tree,asm):
    name=f['name'];kind=NEGATE[name][0]
    defs=[d for d in tree['declarations'] if d['definition'] and d['name'] in (name,name+'_body',part(name))]
    need(leaf_signature(f) and len(defs)==1 and defs[0]['name']==name,'negate declaration '+name)
    d=defs[0]
    need(d['attributes']==['NoInlineAttr','SectionAttr','UsedAttr'] and d['storage']=='external'
         and d['contains_inline_assembly'] and not d['noreturn'] and d['raw_type']==kind+' ('+kind+')'
         and not any(r['caller']==name for r in tree['function_references']),'negate compiler ABI '+name)
    body=asm.split('\n'+name+':')
    need(len(body)==2,'negate definition '+name)
    lines=body[1].split('.Lfunc_end')[0].splitlines()
    ops=[' '.join(line.split()) for line in lines if line.strip() and
         (not line.lstrip().startswith(';') or line.strip() in (';APP',';NO_APP'))]
    barrier=[';APP',';NO_APP']
    double=kind=='sf_u64'
    expected=['ext 4096','ext 0']+(['ld.w %r5, 0','ld.w %r4, %r6'] if double else ['ld.w %r4, 0'])
    expected+=barrier+['xor %r5, %r7' if double else 'xor %r4, %r6']+barrier+['ret']
    need(ops==expected,'negate compiler-only instructions '+name)

def frames(spec):
    return [f for f in spec['functions']if f.get('cpu_boundary',{}).get('kind') in
            ('soft_register_frame','integer_divmod_signed_registers','integer_divmod_unsigned_registers')]

def verify_link(spec,elf,tools):
    expected=frames(spec)
    leaves=[f for f in spec['functions'] if f['name'] in NEGATE]
    if not expected and not leaves:return {}
    if leaves:verify_leaf_sections(leaves,elf)
    text=subprocess.check_output([tools/'llvm-readelf.exe','--wide','--sections','--symbols','--relocations',elf],text=True)
    return inspect_link(expected,text,leaves)

def inspect_link(expected,text,leaves=()):
    # Read the linked symbol and section tables, including all relocations.
    sections={};symbols={};relocs={};section=None
    targets={'.rela.c_'+f['name']for f in expected}
    names={n for f in expected for n in (f['name'],f['name']+'_body',part(f['name']))}
    leaf_relocs={'.rela.c_'+f['name'] for f in leaves}
    names.update(f['name'] for f in leaves)
    for line in text.splitlines():
        if line.startswith('Relocation section '):
            section=line.split("'")[1]
            continue
        need(section not in leaf_relocs or 'R_S1C33_' not in line,'unexpected relocation in negate leaf')
        if section and section in targets and 'R_S1C33_' in line:
            need('native_soft_' in line or 'native_runtime_' in line,'foreign target inside bridge')
        if 'native_soft_' not in line and 'native_runtime_' not in line:continue
        if m:=re.fullmatch(r'\s*\[\s*(\d+)\]\s+(\.c_(?:body_)?(?:native_soft_\w+|native_runtime_(?:map_divide|signed_divide|signed_remainder|unsigned_remainder)(?:_body)?))\s+PROGBITS\s+(\w+)\s+\w+\s+(\w+)\s+\w+\s+AX\s+.*',line):
            need(m[2] not in sections,'duplicate section '+m[2])
            sections[m[2]]=(int(m[1]),int(m[3],16),int(m[4],16))
        elif m:=re.fullmatch(r'\s*\d+:\s+(\w+)\s+(\d+)\s+FUNC\s+(\w+)\s+DEFAULT\s+(\d+)\s+((?:(?:sf|int)_transfer_)?(?:native_soft_\w+|native_runtime_(?:map_divide|signed_divide|signed_remainder|unsigned_remainder)(?:_body)?))\s*',line):
            need(m[5] not in symbols,'duplicate symbol '+m[5])
            symbols[m[5]]=(int(m[4]),int(m[1],16),int(m[2]),m[3])
        elif 'R_S1C33_' in line:
            need('sf_transfer_' not in line and 'int_transfer_' not in line,'reference to non-callable continuation')
            if section in targets:
                m=re.fullmatch(r'\s*(\w+)\s+\w+\s+R_S1C33_REL_([HML])\s+(\w+)\s+(\w+)\s+\+\s+0\s*',line)
                need(m,'malformed body relocation')
                relocs.setdefault(section,[]).append((int(m[1],16),m[2],int(m[3],16),m[4]))
            elif any(word.removeprefix('.c_') in names for word in line.split()):
                need('.c_native_' not in line and line.rstrip().endswith(' + 0'),
                     'direct relocation to interior of register bridge')
    for f in leaves:
        name=f['name']
        need('.c_'+name in sections and '.c_body_'+name not in sections,'negate leaf section '+name)
        idx,pc,size=sections['.c_'+name]
        need(not pc%2 and size==NEGATE[name][1] and symbols.get(name)==(idx,pc,size,'GLOBAL')
             and name+'_body' not in symbols and part(name) not in symbols,'negate leaf symbol '+name)
    rows={}
    for f in expected:
        name=f['name'];body=name+'_body';helper=part(name)
        need(f['cpu_boundary']['body']==body and f['cpu_boundary']['body_section']=='.c_body_'+name,'body profile '+name)
        need('.c_'+name in sections and '.c_body_'+name in sections,'missing bridge section '+name)
        need(name in symbols and helper in symbols and body in symbols,'missing bridge symbol '+name)
        idx,entry,size=sections['.c_'+name]
        bidx,pc,count=sections['.c_body_'+name]
        length=40 if name in UNSIGNED else 42
        call_offset=8 if name in INTEGER else 18
        required_kind=('integer_divmod_signed_registers' if name in SIGNED else
                       'integer_divmod_unsigned_registers' if name in UNSIGNED else 'soft_register_frame')
        need(f['cpu_boundary']['kind']==required_kind,'incorrect frame ABI '+name)
        need(size==length and not entry%2 and pc==entry+length and count>2,'bridge layout '+name)
        need(symbols[name]==(idx,entry,4,'GLOBAL') and symbols[helper]==(idx,entry+4,length-4,'LOCAL')
             and symbols[body]==(bidx,pc,count,'GLOBAL'),'bad symbol coverage '+name)
        need(relocs.get('.rela.c_'+name)==[(entry+call_offset+i*2,c,pc,body)for i,c in enumerate('HML')],
             'invalid C-body CALL '+name)
        rows[name]=dict(public_entry=hex(entry),public_bytes=4,local_continuation=helper,
                        local_address=hex(entry+4),local_bytes=length-4,body=body,body_address=hex(pc),
                        section_bytes=length,call_address=hex(entry+call_offset))
    need({n for n in symbols if n.startswith(('sf_transfer_','int_transfer_'))}=={part(n) for n in rows},'unexpected local continuation')
    return rows

def emitted(text,name):
    # Compiler assembly delimiters distinguish the actual C field accesses
    # and direct CALL from special-register/stack operations written in asm.
    entries=[];continuation=[];owner=None;inline=False
    for line in text.splitlines():
        if line.startswith(name+':'):owner=entries
        elif line.startswith(part(name)+':'):owner=continuation
        elif owner is None:continue
        elif line.strip()==';APP':inline=True
        elif line.strip()==';NO_APP':inline=False
        elif line.lstrip().startswith('.size'):
            need(not inline,'unterminated inline region '+name)
            if owner is continuation:break
            owner=None
        else:
            op=' '.join(line.partition(';')[0].split())
            if op and not op.endswith(':'):owner.append((inline,op))
    if name in INTEGER:
        need(entries==[(True,'pushn %r14'),(True,'sub %sp, 4')],'entry producer '+name)
        expected=[(True,'ld.w %r8, %psr'),(False,'ld.w %r9, %sp'),(False,'call '+name+'_body'),
                  (False,'ld.w %r4, [%sp+0]'),(True,'ld.w %alr, %r4'),
                  (False,'ld.w %r4, [%sp+1]'),(True,'ld.w %ahr, %r4'),(False,'ld.w %r4, [%sp+2]')]
        if name in SIGNED:expected.append((False,'ld.w [%sp+13], %r4'))
        expected.extend([(True,'ld.w %psr, %r4'),(False,'ld.w %r4, [%sp+3]'),(False,'ld.w [%sp+8], %r4'),
                         (False,'ld.w %r4, 0'),(False,'ld.w [%sp+12], %r4'),(True,'add %sp, 4'),
                         (True,'popn %r14'),(False,'ret')])
        need(continuation==expected,'integer producer '+name)
        return [op for is_asm,op in continuation if not is_asm]
    need(entries==[(True,'pushn %r14'),(True,'sub %sp, 3')],'entry producer '+name)
    expected=[]
    for index,special in enumerate(('psr','alr','ahr')):
        expected.extend([(True,'ld.w %r6, %'+special),(False,'ld.w [%sp+'+str(index)+'], %r6')])
    expected.extend([(False,'ld.w %r6, %sp'),(False,'call '+name+'_body')])
    for index,special in enumerate(('psr','alr','ahr')):
        expected.extend([(False,'ld.w %r4, [%sp+'+str(index)+']'),(True,'ld.w %'+special+', %r4')])
    expected.extend([(True,'add %sp, 3'),(True,'popn %r14'),(False,'ret')])
    need(continuation==expected,'continuation producer '+name)
    instructions=[op for is_asm,op in entries+continuation if not is_asm]
    return instructions

def pure_helpers(tree,body):
    # An inline helper can contain assembly even when its caller does not.
    # Check the complete source closure. The linked scan independently
    # rejects any surviving CALL, hardware divide or unresolved transfer.
    definitions={}
    for d in tree['declarations']:
        if d['definition']:definitions.setdefault(d['name'],[]).append(d)
    outgoing={}
    for ref in tree['function_references']:
        outgoing.setdefault(ref['caller'],set()).add(ref['callee'])
    active=set();seen=set()
    def visit(name):
        need(name not in active,'recursive arithmetic helper '+name)
        if name in seen:return
        rows=definitions.get(name,[])
        need(len(rows)==1 and not rows[0]['contains_inline_assembly'],'missing or mixed arithmetic helper '+name)
        if name!=body:
            need(rows[0]['storage']=='static' and rows[0]['attributes']==['AlwaysInlineAttr'],
                 'nonlocal arithmetic helper '+name)
        active.add(name)
        for callee in sorted(outgoing.get(name,())):visit(callee)
        active.remove(name)
        seen.add(name)
    visit(body)
    return sorted(seen-{body})

def register_words(name,compiler,offsets):
    # Partition the entire entry by 16-bit word offsets. The C call
    # includes both EXT words. The two stack operations on each side
    # and all special-register transfers must remain hand written.
    length=40 if name in UNSIGNED else 42
    if name in INTEGER:
        psr=[4,26 if name in SIGNED else 24]
        accumulator=[16,20]
    else:
        psr=[4,26]
        accumulator=[8,12,30,34]
    saved=[0,2,length-6,length-4]
    handwritten=sorted(saved+psr+accumulator)
    need(len(compiler)==len(offsets) and compiler.count('call '+name+'_body')==1,
         'arithmetic producer extent '+name)
    owned=[]
    for op,at in zip(compiler,offsets):
        owned.extend(range(at,at+(6 if op=='call '+name+'_body' else 2),2))
    need(owned==sorted(owned) and sorted(owned+handwritten)==list(range(0,length,2)),
         'arithmetic frame coverage '+name)
    return dict(stack=saved,PSR=psr,ALR_AHR=accumulator,compiler=owned)

def verify_sources(spec,src,out,tools):
    from c_type_introspection import parse_one
    out.mkdir(parents=True,exist_ok=True)
    parsed={};rows={}
    for f in frames(spec)+[v for v in spec['functions'] if v['name'] in NEGATE]:
        path=(src/f['source']).resolve()
        if path not in parsed:
            asm=subprocess.check_output([tools/'clang.exe','--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin',
                '-fno-stack-protector','-Werror','-I',str(src),'-S',str(path),'-o','-'],text=True)
            parsed[path]=parse_one(path,out,False),asm
        tree,asm=parsed[path]
        if f['name'] in NEGATE:
            verify_leaf_source(f,tree,asm)
            continue
        name=f['name'];helper=part(name);body=name+'_body'
        def check(symbol,attr,storage,inline):
            defs=[d for d in tree['declarations'] if d['name']==symbol and d['definition']]
            need(len(defs)==1,'definition '+symbol)
            d=defs[0]
            need(d['storage']==storage and d['attributes']==[attr,'SectionAttr','UsedAttr']
                 and d['contains_inline_assembly']==inline and not d['noreturn'],'attributes '+symbol)
            return d
        head=check(name,'NakedAttr','external',True)
        transfer=check(helper,'NoInlineAttr','static',True)
        algorithm=check(body,'NoInlineAttr','external',False)
        if name in INTEGER:
            header='native_runtime_integer.h'
            offsets=[6,8,14,18,22,24,28,30,32,34,40] if name in SIGNED else [6,8,14,18,22,26,28,30,32,38]
            need(head['raw_type']=='unsigned int (unsigned int, unsigned int)','integer ABI '+name)
            need(transfer['raw_type']=='void (u32, u32)' and
                 algorithm['raw_type']=='void (u32, u32, u32, volatile integer_outputs *)','integer body ABI '+name)
        else:
            header='native_runtime_soft.h'
            offsets=[6,10,14,16,18,24,28,32,40]
            args=f['C_entry_parameters'].strip('()')
            args=', '.join(p.strip().split()[0] for p in args.split(','))
            need(head['raw_type']==f['C_entry_return_type']+' ('+args+')','public ABI '+name)
            need(transfer['raw_type']=='void (void)' and algorithm['raw_type']=='void (volatile sf_cpu_frame *)',
                 'transfer or body ABI '+name)
        refs=[(r['callee'],r['visible_type']) for r in tree['function_references']if r['caller'] in (name,helper)]
        need(refs==[('__builtin_stack_address','void *(void)'),(body,algorithm['raw_type'])],'call graph '+name)
        need(not any(r['callee']==helper for r in tree['function_references']),'C call to private continuation')
        instructions=emitted(asm,name)
        rows[name]=dict(header=hashlib.sha256((src/header).read_bytes()).hexdigest(),
                        source=tree['source_sha256'],entry_type=head['raw_type'],body_type=algorithm['raw_type'],
                        continuation=helper,C_instructions=instructions,C_instruction_offsets=offsets,
                        C_inline_helpers=pure_helpers(tree,body),
                        register_word_offsets=register_words(name,instructions,offsets))
    return rows
