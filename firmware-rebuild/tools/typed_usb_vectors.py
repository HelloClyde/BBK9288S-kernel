"""Exact hardware-vector provenance; these entries are never normal CALL APIs."""
from pathlib import Path
import gzip,hashlib,json,re,struct,subprocess
from native_flow import Image
from c_type_introspection import parse_one
from link_c_module import config

ROOT=Path(__file__).resolve().parents[2]
CATALOG=ROOT/'firmware-rebuild/profiles/typed-usb-vectors-9288s.json'
SOURCE_SHA256='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
def fail(message):raise ValueError('typed USB vector '+message)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def catalog():
    data=json.loads(CATALOG.read_text())
    if data['source_sha256']!=SOURCE_SHA256 or data['schema']!=1:fail('catalog source/schema differs')
    if len(data['slots'])!=2 or {r['address']for r in data['slots']}!={'0x2000064','0x2000168'}:fail('catalog requires exactly the two proven vector positions')
    return data

def validated_vector_slots(body,base,spec,memory):
    data=catalog()
    if spec['source_sha256']!=SOURCE_SHA256 or base!=int(data['base'],16)or sha(body)!=data['body_sha256']:fail('source/base/body differs')
    functions={f['name']:f for f in spec['functions']};active={}
    for row in data['slots']:
        name=row['provider'];start=int(row['original_target'],16)
        exact=[f for f in spec['functions']if int(f['start'],16)<=start<int(f['end'],16)]
        if name not in functions:
            if exact:fail('known IRQ entry covered by wrong provider')
            continue
        f=functions[name]
        if f['return']!='context_transfer'or int(f['start'],16)!=start or int(f['end'],16)!=int(row['provider_end'],16):fail('provider ABI/range differs')
        expected={'kind':'usb_irq_register_frame','body_provider':row['body_provider']}
        if f.get('cpu_boundary')!=expected:fail('provider must use exact existing-C-provider CPU contract')
        if row['body_provider']not in functions:fail('normal C body provider is not recovered')
        body_provider=functions[row['body_provider']]
        if (int(body_provider['start'],16)!=int(row['body_original_target'],16)or
            int(body_provider['end'],16)!=int(row['body_original_end'],16)or
            body_provider.get('return')!='void'or body_provider.get('cpu_boundary')):fail('normal C body provider ABI differs')
        active[int(row['address'],16)]=row
    selected={}
    for row in spec.get('ROM_interrupt_vector_slots',[]):
        at=int(row['address'],16)
        if at in selected:fail('duplicate selected position')
        if at not in {int(r['address'],16)for r in data['slots']}:fail('unknown vector position')
        expected=next(r for r in data['slots']if int(r['address'],16)==at)
        for key in ['original_target','provider','kind']:
            if row.get(key)!=expected[key]:fail('selected target/provider/kind differs')
        if at not in active:fail('selected IRQ provider is not recovered')
        selected[at]=row
    if set(active)!=set(selected):fail('missing known active vector slots')
    if active and (memory is None or memory.base!=base or memory.body!=body):fail('active vectors require the actual native Image/CFG')
    result={}
    for at,row in active.items():
        if at!=base+4*row['vector_number']or struct.unpack_from('<I',body,at-base)[0]!=int(row['original_target'],16):fail('vector word/index differs')
        start=int(row['original_target'],16);end=int(row['provider_end'],16)
        if sha(body[start-base:end-base])!=row['native_entry_sha256']:fail('native interrupt entry bytes differ')
        flow=memory.trace(start)
        if max(i.end for i in flow['instructions'].values())!=end or flow['unresolved']or flow['external_transfers']:fail('native IRQ CFG differs')
        calls=list(flow['calls']);
        if calls!=[int(row['body_original_target'],16)]:fail('native IRQ normal-body edge differs')
        result[at]={'original_target':row['original_target'],'table_kind':row['kind'],'interrupt_provider':row['provider'],
            'body_provider':row['body_provider'],'vector_number':row['vector_number'],'hardware_role':row['hardware_role'],
            'CPU_contract':row['CPU_contract'],'native_entry_sha256':row['native_entry_sha256'],
            'evidence':'profiles/typed-usb-vectors-9288s.json','catalog_sha256':sha(CATALOG.read_bytes()),
            'ordinary_CALL_ABI':False}
    return result

def check_irq_call(tree,name,body):
    providers={'native_usb_dma_irq':'native_usb_commit_write',
               'native_usb_timer0_irq':'native_usb_tick_irq_body',
               'native_usb_timer1_irq':'native_usb_tick_irq_body',
               'native_usb_irq':'native_usb_collect_irq'}
    if providers.get(name)!=body:fail('unknown provider for '+name)
    rows=[d for d in tree['declarations'] if d['name']==name and d['definition']]
    expected={'return':'void','parameters':[],'variadic':False,'unspecified_parameters':False}
    if (len(rows)!=1 or rows[0]['attributes']!=['NoInlineAttr','SectionAttr']or
        rows[0]['signature']!=expected or rows[0]['noreturn']or not rows[0]['contains_inline_assembly']):
        fail('USB IRQ transfer ABI '+name)
    chain=[(d['callee'],d['visible_type']) for d in tree['function_references'] if d['caller']==name]
    if chain!=[(body,'void (void)'),('__builtin_unreachable','void (void) __attribute__((noreturn))')]:
        fail('USB IRQ transfer must call only the declared body before RETI')
    return chain

def validate_vector_C_types(spec,slots,source_root,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);functions={f['name']:f for f in spec['functions']};cache={};proof=[]
    expected={'return':'void','parameters':[],'variadic':False,'unspecified_parameters':False}
    for row in slots.values():
        name=row['interrupt_provider'];path=(Path(source_root)/functions[name]['source']).resolve()
        if path not in cache:
            parsed=parse_one(path,out,False);cache[path]=parsed
            with gzip.open(out/(path.stem+'.AST.json.gz'),'rt')as stream:cache[str(path)+'AST']=json.load(stream)
        found=[d for d in cache[path]['declarations']if d['definition']and d['name']==name]
        if len(found)!=1 or found[0]['signature']!=expected:fail('C interrupt entry declaration differs')
        ast=[n for n in cache[str(path)+'AST']['inner']if n.get('kind')=='FunctionDecl'and n.get('name')==name and any(c.get('kind')=='CompoundStmt'for c in n.get('inner',[]))]
        if len(ast)!=1 or sorted(c['kind']for c in ast[0]['inner']if c['kind'].endswith('Attr'))!=['NoInlineAttr','SectionAttr']:
            fail('USB IRQ must use a compiler-generated non-inlined CALL')
        check_irq_call(cache[path],name,row['body_provider'])
        body=row['body_provider'];body_path=(Path(source_root)/functions[body]['source']).resolve()
        if body_path not in cache:cache[body_path]=parse_one(body_path,out,False)
        actual_body=[d for d in cache[body_path]['declarations']if d['definition']and d['name']==body]
        if len(actual_body)!=1 or actual_body[0]['signature']!=expected or 'NakedAttr'in actual_body[0]['attributes']:
            fail('normal C body must have actual ordinary void(void) definition')
        proof.append({'interrupt_provider':name,'actual_C_signature':expected,'naked_attribute':False,'C_USB_IRQ_call':True,'source_sha256':cache[path]['source_sha256'],
            'body_provider':body,'actual_body_C_signature':actual_body[0]['signature'],'body_source_sha256':cache[body_path]['source_sha256'],
            'ordinary_CALL_ABI':False})
    return proof

def audit_cpu_entry(memory,start,end,kind,body_target):
    """Exact minimal shim, including retained unreachable TaskEntry tail."""
    if kind not in ['usb_irq_register_frame','usb_task_register_frame']:fail('unknown CPU kind')
    prefix=[0x0200,0xa400,0x7500,0xa000,0x0240]if kind=='usb_task_register_frame'else[]
    expected=prefix+[0x020f,0xa420,0xa431,0x0201]
    at=start
    for word in expected:
        ins=memory.decode(at)
        if ins.word!=word or ins.ext or ins.end-at!=2:fail('CPU save/IE prefix differs')
        at=ins.end
    call=memory.decode(at)
    if call.base!='call'or call.delayed or not call.relative or len(call.ext)!=2 or call.end-at!=6 or call.target!=body_target:
        fail('CPU normal C CALL/EXT target differs')
    # The first EXT's low three bits do not affect the branch target. Bind
    # those too to the pinned assembler's signed displacement representation.
    delta=body_target-call.pc
    if call.word!=0x1c00|((delta>>1)&255)or call.ext!=((delta>>19)&8191,(delta>>9)&8191):
        fail('CPU CALL raw opcode/EXT encoding differs')
    at=call.end
    for word in [0x0241,0xa013,0xa002,0x024f,0x04c0]:
        ins=memory.decode(at)
        if ins.word!=word or ins.ext or ins.end-at!=2:fail('CPU restore/RETI tail differs')
        at=ins.end
    if at!=end or end-start!=(34 if prefix else 24):fail('CPU exact footprint differs')
    return {'kind':kind,'entry':hex(start),'end':hex(end),'bytes':end-start,'normal_C_target':hex(body_target),
        'CALL_address':hex(call.address),'CALL_EXT':list(call.ext),'register_save_bytes':72,'hardware_frame_bytes':8,
        'normal_C_CALL_stack_bytes':4,'PSR_IE_OR_mask':'0x10'if prefix else None,
        'unreachable_task_RETI_tail_retained':bool(prefix),'ordinary_CALL_ABI':False}

def validate_vector_module(spec,slots,directory,module,opcodes):
    directory=Path(directory);raw=(directory/'C-probe.bin').read_bytes();first=int(module['address'],16)
    if sha(raw)!=module['sha256']:fail('actual module hash differs')
    memory=Image(raw,first,first,first+len(raw),opcodes)
    listing=subprocess.check_output([str(config.TOOLCHAIN/'llvm-readelf.exe'),'--sections','--wide',str(directory/'C-probe.elf')],text=True)
    sections={}
    for line in listing.splitlines():
        m=re.match(r'\s*\[\s*\d+\]\s+(\S+)\s+PROGBITS\s+([0-9a-fA-F]+)\s+\S+\s+([0-9a-fA-F]+)',line)
        if m:sections[m[1]]=(int(m[2],16),int(m[3],16))
    functions={f['name']:f for f in spec['functions']};proof=[]
    for row in slots.values():
        name=row['interrupt_provider'];body=row['body_provider'];entry=int(module['symbols'][name],16);target=int(module['symbols'][body],16)
        if sections.get('.c_'+name)!=(entry,24)or sections.get('.c_'+body,(None,None))[0]!=target:fail('CPU/body symbols disagree with actual ELF sections')
        if not memory.inside(entry)or not memory.inside(target):fail('CPU/body resolves to old ROM or outside actual module')
        checked=audit_cpu_entry(memory,entry,entry+24,functions[name]['cpu_boundary']['kind'],target)
        proof.append({'interrupt_provider':name,'body_provider':body,'module_sha256':module['sha256'],**checked})
    return proof
