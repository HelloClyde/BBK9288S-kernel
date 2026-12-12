"""Exact original initialized FontOps/CharsetOps fields, separate from glyph data.

This catalog is independently tied to the factory word-copy, DevFont producer,
SDK field types and complete native consumer CFGs. A matching word elsewhere
never qualifies. Ordinary CALL callbacks only; no CPU/IRQ ABI exception.
"""
from pathlib import Path
import hashlib,json,struct
from typed_rom_callbacks import SOURCE_SHA256,_copy_proof,_routine,_constant
ROOT=Path(__file__).resolve().parents[2]
CATALOG=ROOT/'firmware-rebuild/profiles/typed-font-callbacks-9288s.json'
CATALOG_SHA256='6f2c10515f5e1218267f3e14e8ba2198d9bb5366bf652f1d00ef4aee7e9fe42a'
def fail(message):raise ValueError('typed font callback '+message)
def catalog():
    raw=CATALOG.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=CATALOG_SHA256:fail('fixed catalog digest differs')
    data=json.loads(raw)
    if data.get('schema')!=1 or data['source_sha256']!=SOURCE_SHA256:fail('source/schema differs')
    rows=data['slots'];at={int(r['address'],16)for r in rows}
    expected=set(range(0x2252b48,0x2252b74,4))|{a+i*4 for a in (0x2252aa0,0x2252ad0,0x2252b00)for i in (5,6,7,9,10,11)}
    if len(rows)!=29 or at!=expected:fail('exact11+18 field inventory differs')
    if sum(r['kind']=='Font_operation_initialization'for r in rows)!=11 or sum(r['kind']=='Charset_operation_initialization'for r in rows)!=18:fail('field families differ')
    return data

def validated_font_operation_slots(body,base,spec,memory=None):
    data=catalog()
    if base!=0x2000000 or spec.get('source_sha256')!=SOURCE_SHA256:fail('input source/base differs')
    if len(body)!=data['body_bytes']or hashlib.sha256(body).hexdigest()!=data['body_sha256']:fail('original body differs')
    rows={int(r['address'],16):r for r in data['slots']};functions={f['name']:f for f in spec['functions']};starts={int(f['start'],16):f for f in spec['functions']}
    active={}
    for at,row in rows.items():
        target=int(row['original_target'],16);name=row['provider'];function=functions.get(name)
        if target in starts and starts[target]['name']!=name:fail('target has a different original owner')
        if function:
            if int(function['start'],16)!=target or function['end']!=row['provider_end']:fail('provider range differs')
            active[at]=row
        elif any(int(f['start'],16)<=target<int(f['end'],16)for f in spec['functions']):fail('target is inside another recovered range')
    selected={}
    for selection in spec.get('ROM_font_operation_slots',[]):
        at=int(selection['address'],16)
        if at in selected or at not in rows:fail('duplicate or unknown selected field')
        row=rows[at]
        if any(selection.get(k)!=row[k]for k in ('original_target','provider','kind','initialized_RAM_address')):fail('selection target/type/RAM differs')
        if at not in active:fail('selected original provider is absent')
        selected[at]=selection
    if set(selected)!=set(active):fail('active original font fields must all be selected')
    if not active:return {}
    if memory is None or memory.base!=base or memory.body!=body:fail('actual factory Image is required')
    copy=_copy_proof(memory,data['initialized_data_copy']);registration=_routine(memory,data['font_registration'])
    producer=data['font_registration_pointer_store'];ins=registration['instructions']
    if _constant(memory,ins[int(producer['font_ops_constructor'],16)],4)!=0x238043c:fail('FontOps pointer producer differs')
    for key,offset in [('font_ops_store',88),('charset_ops_store',92)]:
        i=ins[int(producer[key],16)]
        if i.word!=0x3c04 or i.ext!=(offset,):fail('DevFont typed operation-pointer store differs')
    for consumer in data['actual_indirect_consumers']:_routine(memory,consumer)
    result={}
    for at,row in active.items():
        if at&3 or struct.unpack_from('<I',body,at-base)[0]!=int(row['original_target'],16):fail('original selected word differs')
        field=row['typed_field'];offset=at-int(copy['ROM_first'],16);ram=int(row['initialized_RAM_address'],16)
        if ram!=int(copy['RAM_first'],16)+offset or offset!=int(row['initialization_offset'],16):fail('exact ROM-copy field offset differs')
        if at!=int(field['record_ROM'],16)+field['offset']or ram!=int(field['record_RAM'],16)+field['offset']:fail('SDK typed record field offset differs')
        result[at]={'original_target':row['original_target'],'table_kind':row['kind'],'provider':row['provider'],
            'evidence':'profiles/typed-font-callbacks-9288s.json','catalog_sha256':CATALOG_SHA256,'C_signature':row['C_signature'],
            'native_consumer_proof':{**copy,'ROM_to_RAM_offset':hex(offset),'initialized_RAM_address':hex(ram),
                'typed_field':field,'DevFont_producer_CFG':data['font_registration']['start'],'DevFont_field_store_verified':True,
                'actual_indirect_consumer_CFGs_verified':len(data['actual_indirect_consumers']),
                'arbitrary_word_value_classification_used':False}}
    return result
