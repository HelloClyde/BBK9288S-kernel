import os,sys,json,gzip,copy,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2];TOOLS=ROOT/'firmware-rebuild/tools';sys.path.insert(0,str(TOOLS))
from native_flow import Image
from typed_callback_expected import ORDINARY_CALLBACKS_90,COPY_CALLBACKS_4
from test_c_recovery import config
import typed_rom_callbacks as typed
class CopyCatalogTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.body=config.SOURCE.read_bytes()[64:];ops=json.loads(gzip.decompress((ROOT/'firmware-rebuild/build/system-linked/native/opcode-map.json.gz').read_bytes()))['entries'];cls.image=Image(cls.body,0x2000000,0x2000e54,0x2099016,ops);cls.spec=json.loads((ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json').read_text());cls.catalog=typed.catalog()
 def valid(self,s=None):return typed.validated_callback_slots(self.body,0x2000000,s or self.spec,self.image)
 def test_all75_and_four_exact_copy_field_mappings(self):
  rows=self.valid();self.assertEqual({at:r['provider']for at,r in rows.items()},ORDINARY_CALLBACKS_90)
  self.assertEqual(set(rows)&COPY_CALLBACKS_4,COPY_CALLBACKS_4)
  for at,offset,field in [(0x2252758,60,140),(0x2252768,76,156)]:
   actual=rows[at]['native_consumer_proof']['typed_field'];self.assertEqual(actual['offset'],offset);self.assertEqual(actual['GC_method_offset'],field)
 def test_missing_active_copy_field_rejected(self):
  s=copy.deepcopy(self.spec);s['ROM_provider_slots']=[r for r in s['ROM_provider_slots']if r['address']!='0x2252758']
  with self.assertRaisesRegex(ValueError,'missing known active'):self.valid(s)
 def test_unknown_unclassified_position_cannot_become_slot(self):
  s=copy.deepcopy(self.spec);r=copy.deepcopy(s['ROM_provider_slots'][-1]);r['address']='0x2250000';s['ROM_provider_slots'].append(r)
  with self.assertRaisesRegex(ValueError,'unknown selected'):self.valid(s)
 def test_wrong_provider_or_duplicate_rejected(self):
  for duplicate in [False,True]:
   s=copy.deepcopy(self.spec)
   if duplicate:s['ROM_provider_slots'].append(s['ROM_provider_slots'][-1])
   else:s['ROM_provider_slots'][-1]['provider']='native_gui_fb2_Blit'
   with self.assertRaises(ValueError):self.valid(s)
 def test_consumer_method_offset_cannot_be_relabelled(self):
  cat=copy.deepcopy(self.catalog);row=next(r for r in cat['slots']if r['address']=='0x2252758');row['typed_field']['GC_method_offset']=144
  with patch.object(typed,'catalog',return_value=cat):
   with self.assertRaisesRegex(ValueError,'exact typed GC field'):self.valid()
 def test_without_copy_family_retains_exact_other71_current_fields(self):
  s=copy.deepcopy(self.spec);s['functions']=[f for f in s['functions']if f['name']not in {'native_gui_MoveWindow','native_gui_BitBlt','native_gui_gal_CopyBox','native_gui_gal_CrossBlit','native_gui_fb2_CopyBox','native_gui_fb2_Blit','native_gui_packed2_GetBox','native_gui_packed2_PutBox','native_gui_packed2_GetRow','native_gui_packed2_UnpackRow'}];s['ROM_provider_slots']=[r for r in s['ROM_provider_slots']if r['address']not in {'0x2252758','0x2252768','0x225285c','0x2252860'}];self.assertEqual({at:r['provider']for at,r in self.valid(s).items()},{at:n for at,n in ORDINARY_CALLBACKS_90.items()if at not in COPY_CALLBACKS_4})

class PointerIdentityTests(unittest.TestCase):
 def test_only_exact_completed72_identity_and_qualified_DMA_word(self):
  from gui_move_bitblt_trace import CopyRemote,STATE,DMA
  r=object.__new__(CopyRemote);r.active=[];r.raw_normalizations=[];source=0x27fd100;transfer={'source':source,'bytes':7,'complete_before_return':True};r.retired=[{'id':1,'sources':[source],'frame_first':source-8,'frame_end':source+80,'retired_after_DMA_complete':True,'DMA':[transfer]}]
  raw=bytearray(140);raw[0:4]=source.to_bytes(4,'little');raw[132:136]=source.to_bytes(4,'little');before=bytes(raw);out=r.normalize(STATE,raw)
  self.assertEqual(out[4:132],before[4:132]);self.assertEqual(len(r.raw_normalizations),2)
  unrelated=bytes.fromhex('00000080000000000000000000000000');self.assertEqual(r.normalize(DMA,unrelated),unrelated)
  raw=bytearray(16);raw[4:8]=(0x30000000|source+7).to_bytes(4,'little');out=r.normalize(DMA,raw);self.assertEqual(int.from_bytes(out[4:8],'little'),0x3e000007);self.assertEqual(out[:4]+out[8:],raw[:4]+raw[8:])
 def test_active_or_incomplete_owner_never_normalizes(self):
  from gui_move_bitblt_trace import CopyRemote,STATE
  r=object.__new__(CopyRemote);r.raw_normalizations=[];r.active=[1];r.retired=[{'sources':[0x27fd100]}]
  with self.assertRaisesRegex(AssertionError,'actual PutBox return'):r.normalize(STATE,bytes(140))
if __name__=='__main__':unittest.main(verbosity=2)
