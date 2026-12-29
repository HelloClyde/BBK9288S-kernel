"""Three initialized CharsetOps matchers. Only ISO and GBK are in FindCharset."""
from pathlib import Path
import hashlib,json,struct
from typed_rom_callbacks import SOURCE_SHA256,_copy_proof,_routine,_constant
ROOT=Path(__file__).resolve().parents[2]
CATALOG=ROOT/'firmware-rebuild/profiles/typed-font-lifecycle-callbacks-9288s.json'
CATALOG_SHA256='f186a1647881f2d62f6900428e9ed7a693686db2d0017c62c69618b0535c8a12'
def fail(message):raise ValueError('typed font lifecycle '+message)
def catalog():
    raw=CATALOG.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=CATALOG_SHA256:fail('catalog digest differs')
    d=json.loads(raw)
    if d['schema']!=1 or d['source_sha256']!=SOURCE_SHA256:fail('source/schema differs')
    if len(d['slots'])!=3 or {int(r['address'],16)for r in d['slots']}!={0x2252ac0,0x2252af0,0x2252b20}:fail('exact three fields differ')
    return d
def validated_font_lifecycle_slots(body,base,spec,memory=None):
    d=catalog()
    if base!=0x2000000 or spec.get('source_sha256')!=SOURCE_SHA256:fail('source/base differs')
    if len(body)!=d['body_bytes']or hashlib.sha256(body).hexdigest()!=d['body_sha256']:fail('factory body differs')
    rows={int(r['address'],16):r for r in d['slots']};functions={f['name']:f for f in spec['functions']};active={}
    for at,r in rows.items():
        target=int(r['original_target'],16);f=functions.get(r['provider'])
        if f:
            if f['start']!=r['original_target']or f['end']!=r['provider_end']:fail('provider range differs')
            active[at]=r
        if any(int(x['start'],16)<=target<int(x['end'],16)and x['name']!=r['provider']for x in spec['functions']):fail('different target owner')
    selected={}
    for s in spec.get('ROM_font_lifecycle_slots',[]):
        at=int(s['address'],16)
        if at in selected or at not in active:fail('duplicate/unknown/inactive field')
        if any(s.get(k)!=rows[at][k]for k in ('original_target','provider','kind','initialized_RAM_address')):fail('selected field metadata differs')
        selected[at]=s
    if set(selected)!=set(active):fail('all active fields must be selected')
    if not active:return {}
    if memory is None or memory.base!=base or memory.body!=body:fail('actual factory Image required')
    copy=_copy_proof(memory,d['initialized_data_copy']);producer=_routine(memory,d['font_registration'])
    for c in d['consumers']:_routine(memory,c)
    ins=memory.trace(0x2031f9e)['instructions']
    if _constant(memory,ins[0x2031faa],5)!=0x2380424:fail('lookup table constructor differs')
    if ins[0x2031fa2].word!=0x6c01 or ins[0x2031fc0].word!=0x6011 or ins[0x2031fc6].word!=0x6811:fail('lookup two-entry bounds differ')
    if ins[0x2031fc8].base!='jrule'or not ins[0x2031fc8].delayed or ins[0x2031fc8].target!=0x2031fa6:fail('lookup loop edge differs')
    if ins[0x2031fb4].word!=0x3044 or ins[0x2031fb4].ext!=(32,)or ins[0x2031fb8].word!=0x704:fail('typed matcher load/CALL differs')
    if ins[0x2031fba].word!=0x2e26 or ins[0x2031fbc].word!=0x6814:fail('request argument/bool-one comparison differs')
    p=producer['instructions']
    if p[0x2032b2a].word!=0x6cf6 or p[0x2032b2c].word!=0x3cf6 or p[0x2032b2c].ext!=(0x1149,0x10e8):fail('font-count producer differs')
    for i,target in enumerate((0x2380394,0x23803f4)):
        if memory.read32(0x2252b30+i*4)!=target:fail('two charset record pointers differ')
    result={}
    for at,r in active.items():
        field=r['typed_field'];ram=int(r['initialized_RAM_address'],16)
        if field['record']!='T_GUI_CharsetOps'or field['field']!='is_this_charset'or field['offset']!=32:fail('SDK field differs')
        if at!=int(field['record_ROM'],16)+32 or ram!=int(field['record_RAM'],16)+32:fail('typed record positions differ')
        offset=at-int(copy['ROM_first'],16)
        if ram!=int(copy['RAM_first'],16)+offset or offset!=int(r['initialization_offset'],16):fail('copy offset differs')
        if struct.unpack_from('<I',body,at-base)[0]!=int(r['original_target'],16):fail('factory target word differs')
        registered=at!=0x2252af0
        if not registered:
            # The GB2312 record is initialized but not in the native two-entry list.
            # Verify all six other typed methods of this exact SDK record.
            from typed_font_callbacks import validated_font_operation_slots
            methods=validated_font_operation_slots(body,base,spec,memory)
            for off in (20,24,28,36,40,44):
                adjacent=methods.get(0x2252ad0+off,{}).get('native_consumer_proof',{}).get('typed_field',{})
                if adjacent.get('record_ROM')!='0x2252ad0' or adjacent.get('record_RAM')!='0x23803c4' or adjacent.get('offset')!=off:
                    fail('GB2312 neighboring CharsetOps method differs')
            if ram!=0x23803e4 or memory.read32(0x2252adc)!=0x209b21c or body[0x9b21c:0x9b223]!=b'GB2312\0':
                fail('GB2312 record identity differs')
        result[at]={'original_target':r['original_target'],'table_kind':r['kind'],'provider':r['provider'],'C_signature':r['C_signature'],'evidence':'profiles/typed-font-lifecycle-callbacks-9288s.json','catalog_sha256':CATALOG_SHA256,'native_consumer_proof':{**copy,'typed_field':field,'initialized_RAM_address':hex(ram),'two_entry_lookup_verified':True,'in_native_two_entry_lookup':registered,'native_consumer_proven':registered,'InitRawFonts_count_and_full_CFG_verified':True,'SetDefaultCharset_full_CFG_verified':True,'arbitrary_word_value_classification_used':False}}
    return result
