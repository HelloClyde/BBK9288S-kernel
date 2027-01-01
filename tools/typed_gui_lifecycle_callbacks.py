"""Exact VBF/IAL initialized fields required by the GUI lifecycle family."""
from pathlib import Path
import hashlib,json,struct
from typed_rom_callbacks import SOURCE_SHA256,_copy_proof,_routine,_constant
ROOT=Path(__file__).resolve().parents[2]
CATALOG=ROOT/'firmware-rebuild/profiles/typed-gui-lifecycle-callbacks-9288s.json'
CATALOG_SHA256='adc43d452fdee2226bee07af93da3615bfbcb9dfedd06cfe7a5884b22ee17380'
def fail(message):raise ValueError('GUI lifecycle callback '+message)
def catalog():
 raw=CATALOG.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=CATALOG_SHA256:fail('fixed catalog hash differs')
 d=json.loads(raw)
 expected=set(range(0x2252cb8,0x2252ce4,4))|{0x22527a0}
 if d['schema']!=1 or d['source_sha256']!=SOURCE_SHA256 or len(d['slots'])!=12 or {int(r['address'],0)for r in d['slots']}!=expected:fail('exact eleven VBF and one IAL fields differ')
 return d
def validated_gui_lifecycle_slots(body,base,spec,memory=None):
 d=catalog()
 if base!=0x2000000 or spec['source_sha256']!=SOURCE_SHA256 or len(body)!=d['body_bytes']or hashlib.sha256(body).hexdigest()!=d['body_sha256']:fail('factory input differs')
 functions={f['name']:f for f in spec['functions']};active={}
 for row in d['slots']:
  target=int(row['original_target'],0);f=functions.get(row['provider']);at=int(row['address'],0)
  if f:
   if f['start']!=row['original_target']or f['end']!=row['provider_end']:fail('provider original range differs')
   active[at]=row
  if any(int(x['start'],0)<=target<int(x['end'],0)and x['name']!=row['provider']for x in spec['functions']):fail('different recovered original owner')
 selected={}
 for s in spec.get('ROM_gui_lifecycle_slots',[]):
  at=int(s['address'],0)
  if at in selected or at not in active:fail('duplicate, unknown or inactive field')
  if any(s.get(k)!=active[at][k]for k in ('original_target','provider','kind','initialized_RAM_address')):fail('selection target/type/RAM differs')
  selected[at]=s
 if set(selected)!=set(active):fail('all active fields must be selected')
 if not active:return {}
 if memory is None or memory.base!=base or memory.body!=body:fail('actual factory Image required')
 copy=_copy_proof(memory,d['initialized_data_copy']);vbf=_routine(memory,d['VBF_registration'])['instructions'];ial=_routine(memory,d['IAL_registration'])['instructions'];reader=_routine(memory,d['IAL_consumer'])['instructions']
 for row in d['actual_FontOps_consumers']:_routine(memory,row)
 if _constant(memory,vbf[0x203340e],6)!=108 or _constant(memory,vbf[0x20334aa],4)!=0x23805ac:fail('VBF allocation/typed table constructor differs')
 if vbf[0x203345a].word!=0x3c40 or vbf[0x203345a].ext!=(92,)or vbf[0x20334b0].word!=0x3c04 or vbf[0x20334b0].ext!=(88,)or vbf[0x20334b6].word!=0x3c04 or vbf[0x20334b6].ext!=(104,):fail('VBF DevFont typed fields differ')
 if _constant(memory,ial[0x2007c84],4)!=0x2380070 or ial[0x2007c8a].word!=0x3cf4 or ial[0x2007c8a].ext!=(4404,332):fail('IAL record producer differs')
 if reader[0x2036ba2].word!=0x3044 or reader[0x2036ba2].ext!=(36,)or reader[0x2036ba6].word!=0x604:fail('IAL GetKeyboardState typed consumer differs')
 result={}
 for at,row in active.items():
  ram=int(row['initialized_RAM_address'],0);field=row['typed_field'];offset=at-int(copy['ROM_first'],0)
  if struct.unpack_from('<I',body,at-base)[0]!=int(row['original_target'],0):fail('original field word differs')
  if ram!=int(copy['RAM_first'],0)+offset or offset!=int(row['initialization_offset'],0):fail('ROM word-copy position differs')
  if at!=int(field['record_ROM'],0)+field['offset']or ram!=int(field['record_RAM'],0)+field['offset']:fail('typed field offset differs')
  result[at]={'original_target':row['original_target'],'table_kind':row['kind'],'provider':row['provider'],'C_signature':row['C_signature'],'evidence':'profiles/typed-gui-lifecycle-callbacks-9288s.json','catalog_sha256':CATALOG_SHA256,'native_consumer_proof':{**copy,'initialized_RAM_address':hex(ram),'typed_field':field,'VBF_DevFont_and_IAL_producers_verified':True,'actual_consumers_complete_CFG_verified':True,'arbitrary_word_value_classification_used':False}}
 return result
