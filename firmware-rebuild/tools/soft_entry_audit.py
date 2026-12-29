"""Reject any change to the split arithmetic register bridge.

The public symbol really is four bytes. Its only legal continuation is a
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

def frames(spec):
    return [f for f in spec['functions']if f.get('cpu_boundary',{}).get('kind') in
            ('soft_register_frame','integer_divmod_signed_registers','integer_divmod_unsigned_registers')]

def verify_link(spec,elf,tools):
    expected=frames(spec)
    if not expected:return {}
    text=subprocess.check_output([tools/'llvm-readelf.exe','--wide','--sections','--symbols','--relocations',elf],text=True)
    return inspect_link(expected,text)

def inspect_link(expected,text):
    # Read the linked symbol and section tables, including all relocations.
    sections={};symbols={};relocs={};section=None
    targets={'.rela.c_'+f['name']for f in expected}
    names={n for f in expected for n in (f['name'],f['name']+'_body',part(f['name']))}
    for line in text.splitlines():
        if line.startswith('Relocation section '):
            section=line.split("'")[1]
            continue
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
    for f in frames(spec):
        path=(src/f['source']).resolve()
        if path not in parsed:
            asm=subprocess.check_output([tools/'clang.exe','--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin',
                '-fno-stack-protector','-Werror','-I',str(src),'-S',str(path),'-o','-'],text=True)
            parsed[path]=parse_one(path,out,False),asm
        tree,asm=parsed[path]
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
