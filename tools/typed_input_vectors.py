"""Pinned input hardware-vector provenance, CPU frame and C body types.

The catalog proves one physical vector position. Matching words elsewhere do
not become pointers, and this IRQ is never described as an ordinary CALL API.
"""
from pathlib import Path
import json,hashlib,struct,subprocess,re
from native_flow import Image
from c_type_introspection import parse_one
from link_c_module import config
ROOT=Path(__file__).resolve().parents[2]
CATALOG=ROOT/'firmware-rebuild/profiles/typed-input-vectors-9288s.json'
SOURCE='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
def fail(message):raise ValueError('typed input IRQ '+message)
def sha(b):return hashlib.sha256(b).hexdigest()
def validated_input_vector_slots(body,base,spec,memory):
    if not CATALOG.exists():
        if spec.get('ROM_input_interrupt_vector_slots'):fail('missing independent catalog')
        return{}
    d=json.loads(CATALOG.read_text())
    if d['schema']!=1 or d['source_sha256']!=SOURCE or spec['source_sha256']!=SOURCE or base!=0x2000000 or sha(body)!=d['body_sha256']:fail('original input differs')
    if len(d['slots'])!=1 or d['slots'][0]['address']!='0x2000118' or d['slots'][0]['vector_number']!=70:fail('catalog must contain exactly native vector70')
    byname={f['name']:f for f in spec['functions']};active={}
    for row in d['slots']:
        at=int(row['address'],0);first=int(row['original_target'],0);last=int(row['provider_end'],0);name=row['provider']
        if name not in byname:continue
        f=byname[name]
        if(int(f['start'],0),int(f['end'],0),f['return'])!=(first,last,'context_transfer'):fail('entry range/ABI differs')
        expected={'kind':'gpio_adc_irq_register_frame','body':row['body'],'body_section':'.c_body_'+name}
        if f.get('cpu_boundary')!=expected:fail('CPU/body declaration differs')
        if at!=base+4*row['vector_number']or struct.unpack_from('<I',body,at-base)[0]!=first:fail('native vector position/word differs')
        if sha(body[first-base:last-base])!=row['native_entry_sha256']:fail('native IRQ body hash differs')
        if memory is None or memory.base!=base or memory.body!=body:fail('actual original CFG required')
        flow=memory.trace(first)
        if max(i.end for i in flow['instructions'].values())!=last or flow['calls']or flow['unresolved']or flow['external_transfers']:fail('native leaf IRQ CFG differs')
        if memory.decode(first).word!=0x0205 or memory.decode(last-4).word!=0x0245 or memory.decode(last-2).word!=0x04c0:fail('native IRQ push/pop/RETI contract differs')
        active[at]=row
    selected={int(r['address'],0):r for r in spec.get('ROM_input_interrupt_vector_slots',[])}
    if len(selected)!=len(spec.get('ROM_input_interrupt_vector_slots',[]))or set(selected)!=set(active):fail('selected slots differ from active independently proved vectors')
    result={}
    for at,row in active.items():
        for key in('original_target','provider','kind'):
            if selected[at].get(key)!=row[key]:fail('profile cannot change catalog provenance')
        result[at]={'original_target':row['original_target'],'table_kind':row['kind'],'interrupt_provider':row['provider'],'body_provider':row['body'],'input_irq_body_helper':True,'vector_number':70,'hardware_role':row['hardware_role'],'CPU_contract':row['CPU_contract'],'native_entry_sha256':row['native_entry_sha256'],'catalog_sha256':sha(CATALOG.read_bytes()),'evidence':'profiles/typed-input-vectors-9288s.json','ordinary_CALL_ABI':False}
    return result

def validate_input_vector_C_types(spec,slots,source_root,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);functions={f['name']:f for f in spec['functions']};cache={};rows=[]
    expected={'return':'void','parameters':[],'variadic':False,'unspecified_parameters':False}
    for row in slots.values():
        name,body=row['interrupt_provider'],row['body_provider'];path=(Path(source_root)/functions[name]['source']).resolve()
        if path not in cache:cache[path]=parse_one(path,out,False)
        declarations=cache[path]['declarations'];entry=[x for x in declarations if x['definition']and x['name']==name];ordinary=[x for x in declarations if x['definition']and x['name']==body]
        if (len(entry)!=1 or entry[0]['signature']!=expected or entry[0]['noreturn']or
                entry[0]['attributes']!=['NoInlineAttr','SectionAttr','UsedAttr']or
                not entry[0]['contains_inline_assembly']):fail('pen IRQ entry ABI')
        chain=[(x['callee'],x['visible_type']) for x in cache[path]['function_references'] if x['caller']==name]
        if chain!=[(body,'void (void)'),('__builtin_unreachable','void (void) __attribute__((noreturn))')]:
            fail('pen IRQ must call only the pen handler before RETI')
        if len(ordinary)!=1 or ordinary[0]['signature']!=expected or'NakedAttr'in ordinary[0]['attributes']:fail('actual ordinary C body type differs')
        rows.append({'interrupt_provider':name,'actual_C_signature':entry[0]['signature'],'naked_attribute':False,'C_IRQ_call':True,'ordinary_body_helper':body,'actual_body_C_signature':ordinary[0]['signature'],'source_sha256':cache[path]['source_sha256'],'ordinary_CALL_ABI':False})
    return rows

def validate_input_vector_module(spec,slots,directory,module,opcodes):
    directory=Path(directory);raw=(directory/'C-probe.bin').read_bytes();base=int(module['address'],0)
    if sha(raw)!=module['sha256']:fail('module hash differs')
    memory=Image(raw,base,base,base+len(raw),opcodes);sections={}
    for line in subprocess.check_output([str(config.TOOLCHAIN/'llvm-readelf.exe'),'--sections','--wide',str(directory/'C-probe.elf')],text=True).splitlines():
        m=re.match(r'\s*\[\s*\d+\]\s+(\S+)\s+PROGBITS\s+([0-9a-fA-F]+)\s+\S+\s+([0-9a-fA-F]+)',line)
        if m:sections[m[1]]=(int(m[2],16),int(m[3],16))
    rows=[]
    for row in slots.values():
        name,body=row['interrupt_provider'],row['body_provider'];entry=int(module['symbols'][name],0);target=int(module['C_bodies'][body],0)
        if sections.get('.c_'+name)!=(entry,24)or sections.get('.c_body_'+name,(None,None))[0]!=target:fail('CPU/ordinary body sections differ')
        at=entry
        for word in(0x020f,0xa420,0xa431,0x0201):
            ins=memory.decode(at)
            if ins.word!=word or ins.ext or ins.end-at!=2:fail('CPU complete save prefix differs')
            at=ins.end
        call=memory.decode(at)
        if call.base!='call'or call.delayed or not call.relative or len(call.ext)!=2 or call.end-at!=6 or call.target!=target:fail('actual CPU CALL is not the linked ordinary body')
        delta=target-call.pc
        if call.word!=(0x1c00|((delta>>1)&255))or call.ext!=((delta>>19)&8191,(delta>>9)&8191):fail('raw CALL/EXT encoding differs')
        at=call.end
        for word in(0x0241,0xa013,0xa002,0x024f,0x04c0):
            ins=memory.decode(at)
            if ins.word!=word or ins.ext or ins.end-at!=2:fail('CPU complete restore/RETI differs')
            at=ins.end
        if at!=entry+24 or not memory.inside(target):fail('CPU exact footprint/body placement differs')
        rows.append({'interrupt_provider':name,'ordinary_body_helper':body,'module_sha256':module['sha256'],'kind':'gpio_adc_irq_register_frame','entry':hex(entry),'bytes':24,'ordinary_C_target':hex(target),'saved_GPR_ALR_AHR_bytes':72,'hardware_PSR_PC_bytes':8,'ordinary_C_CALL_bytes':4,'ordinary_CALL_ABI':False})
    return rows
