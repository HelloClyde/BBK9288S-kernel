"""Thirteen exact remaining IAL fields; no address-value pointer guessing."""
from pathlib import Path
import hashlib,json,struct
from typed_rom_callbacks import SOURCE_SHA256,_routine,_copy_proof,_constant
ROOT=Path(__file__).resolve().parents[2]
CATALOG=ROOT/'firmware-rebuild/profiles/typed-gui-event-callbacks-9288s.json'
CATALOG_SHA256='b7d9e0d53ecd929fb11017bf54b18f3f9769129fa389d05865f5f06a351a4802'

def fail(message):raise ValueError('GUI event callback '+message)

def catalog():
    raw=CATALOG.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=CATALOG_SHA256:fail('fixed catalog hash differs')
    value=json.loads(raw)
    expected=set(range(0x225277c,0x22527b4,4))-{0x22527a0}
    if value['schema']!=1 or value['source_sha256']!=SOURCE_SHA256 or len(value['slots'])!=13 or {int(r['address'],0)for r in value['slots']}!=expected:
        fail('exact thirteen IAL fields differ')
    return value

def validated_gui_event_slots(body,base,spec,memory=None):
    value=catalog()
    if base!=0x2000000 or spec['source_sha256']!=SOURCE_SHA256 or len(body)!=value['body_bytes']or hashlib.sha256(body).hexdigest()!=value['body_sha256']:
        fail('factory input differs')
    functions={f['name']:f for f in spec['functions']};active={}
    for row in value['slots']:
        target=int(row['original_target'],0);function=functions.get(row['provider']);at=int(row['address'],0)
        if function:
            if function['start']!=row['original_target']or function['end']!=row['provider_end']or function['return']!=row['C_signature']['return']:
                fail('provider original range/return differs')
            active[at]=row
        if any(int(f['start'],0)<=target<int(f['end'],0)and f['name']!=row['provider']for f in spec['functions']):
            fail('different recovered owner')
    selected={}
    for row in spec.get('ROM_gui_event_slots',[]):
        at=int(row['address'],0)
        if at in selected or at not in active:fail('duplicate, unknown or inactive field')
        if any(row.get(k)!=active[at][k]for k in ['original_target','provider','kind','initialized_RAM_address']):
            fail('selection target/type/RAM differs')
        selected[at]=row
    if set(selected)!=set(active):fail('all active fields must be selected')
    if not active:return {}
    if memory is None or memory.base!=base or memory.body!=body:fail('actual factory Image required')
    copy=_copy_proof(memory,value['initialized_data_copy'])
    registration=_routine(memory,value['IAL_registration'])['instructions']
    if _constant(memory,registration[0x2007c84],4)!=0x2380070 or registration[0x2007c8a].word!=0x3cf4 or registration[0x2007c8a].ext!=(4404,332):
        fail('IAL record producer differs')
    consumers=[_routine(memory,row)['instructions']for row in value['actual_indirect_consumers']]
    for index,load,call,offset,delayed in [(0,0x20374b2,0x20374b6,52,True),
        (1,0x2036bc6,0x2036bca,4,True),(1,0x2036bdc,0x2036be0,8,False),
        (1,0x2036bf0,0x2036bf4,16,False),(2,0x2036de8,0x2036dec,36,False)]:
        ld=consumers[index][load];branch=consumers[index][call]
        if ld.word!=0x3044 or ld.ext!=(offset,)or branch.base!='call'or branch.delayed!=delayed or branch.word not in (0x604,0x704):
            fail('actual SDK-field consumer CALL/EXT differs')
    producer=_routine(memory,value['IdleHandler_producer'])['instructions']
    idle_consumer=_routine(memory,value['IdleHandler_consumer'])['instructions']
    # Independently bind the actual producer constant and queue field store;
    # the compiled C producer assigns the precisely typed function field.
    constructs=[i for i in producer.values()if _constant(memory,i,4)==0x20374a8]
    if len(constructs)!=1:fail('IdleHandler code constructor differs')
    store=memory.decode(constructs[0].end)
    if store.word!=0x3cf4 or store.ext!=(4425,4420):fail('IdleHandler queue+12 store differs')
    expected_idle={0x2037a5c:(0x3014,(12,)),0x2037a60:(0x2e16,()),
                   0x2037a62:(0x704,()),0x2037a64:(0x6c17,())}
    if any((idle_consumer[at].word,idle_consumer[at].ext)!=wanted for at,wanted in expected_idle.items()):
        fail('actual GetMessage queue+12/pointer/IsReturn/delayed CALL differs')
    resume=idle_consumer[0x2037a66]
    if resume.base!='jp'or resume.target!=0x2037746 or resume.delayed:
        fail('GetMessage ignores callback return and resumes queue loop')
    result={}
    for at,row in active.items():
        field=row['typed_field'];ram=int(row['initialized_RAM_address'],0);offset=at-int(copy['ROM_first'],0)
        if struct.unpack_from('<I',body,at-base)[0]!=int(row['original_target'],0):fail('original field word differs')
        if ram!=int(copy['RAM_first'],0)+offset or offset!=int(row['initialization_offset'],0):fail('ROM word-copy position differs')
        if field['record']!='T_IAL_Input'or at!=int(field['record_ROM'],0)+field['offset']or ram!=int(field['record_RAM'],0)+field['offset']:
            fail('actual SDK typed field offset differs')
        result[at]={'original_target':row['original_target'],'table_kind':row['kind'],'provider':row['provider'],
                    'C_signature':row['C_signature'],'evidence':'profiles/typed-gui-event-callbacks-9288s.json',
                    'catalog_sha256':CATALOG_SHA256,'native_consumer_proof':{**copy,'initialized_RAM_address':hex(ram),
                    'typed_field':field,'IAL_producer_and_indirect_consumers_complete_CFG_verified':True,
                    'arbitrary_word_value_classification_used':False}}
    return result
