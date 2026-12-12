"""Exact factory fields, SDK identities and mutated provenance guards."""
from pathlib import Path
import copy,gzip,hashlib,json,sys,unittest
from unittest.mock import patch
F=Path(__file__).resolve().parents[1];sys.path.insert(0,str(F/'tools'))
from test_c_recovery import config
from native_flow import Image
import typed_rom_callbacks as T

NEW15={0x2252744:'native_gui_fb2_PutHLine',0x2252748:'native_gui_fb2_GetHLine',
 0x2252750:'native_gui_fb2_PutVLine',0x2252754:'native_gui_fb2_GetVLine',
 0x2252760:'native_gui_fb2_GetBox',0x2252770:'native_gui_fb2_PutImageArea',
 0x2252838:'native_gui_gal_GetPalette',0x225283c:'native_gui_gal_SetPalette',
 0x2252850:'native_gui_gal_GetBox',0x2252868:'native_gui_gal_PutHLine',
 0x225286c:'native_gui_gal_GetHLine',0x2252874:'native_gui_gal_PutVLine',
 0x2252878:'native_gui_gal_GetVLine',0x22528a0:'native_gui_gal_PutImageArea',
 0x22528a4:'native_gui_gal_PutSubImageArea'}

class RemainingFields(unittest.TestCase):
 @classmethod
 def setUpClass(c):
  c.spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text())
  c.body=config.SOURCE.read_bytes()[64:]
  with gzip.open(F/'build/system-linked/native/opcode-map.json.gz','rt')as f:op=json.load(f)['entries']
  c.memory=Image(c.body,0x2000000,0x2000e54,0x2099016,op);c.data=T.catalog()
 def check(self,spec=None,data=None):
  with patch.object(T,'catalog',return_value=self.data if data is None else data):
   return T.validated_callback_slots(self.body,0x2000000,self.spec if spec is None else spec,self.memory)
 def test_fixed_new15_and_copy_RAM_identity(self):
  rows=self.check();self.assertEqual(len(rows),90)
  self.assertEqual({a:r['provider']for a,r in rows.items()if a in NEW15},NEW15)
  for at in NEW15:self.assertEqual(int(rows[at]['native_consumer_proof']['initialized_RAM_address'],16),0x2380000+at-0x225270c)
 def test_all75_predecessor_rows_byte_semantics_unchanged(self):
  raw=json.dumps(self.data['slots'][:75],sort_keys=True,separators=(',',':')).encode()
  self.assertEqual(hashlib.sha256(raw).hexdigest(),'8f4c9568c2700c411a4690d110837de656fc63c14e13b5f3a75c48f08e18f5de')
 def test_inactive_new_providers_do_not_activate_fields(self):
  s=copy.deepcopy(self.spec);names={f['name']for f in s['functions'][-19:]}
  s['functions']=[f for f in s['functions']if f['name']not in names]
  s['ROM_provider_slots']=[r for r in s['ROM_provider_slots']if int(r['address'],16)not in NEW15]
  self.assertEqual(len(self.check(s)),75)
 def test_missing_active_field_rejected(self):
  s=copy.deepcopy(self.spec);s['ROM_provider_slots']=[r for r in s['ROM_provider_slots']if r['address']!='0x2252744']
  with self.assertRaises(ValueError):self.check(s)
 def test_duplicate_and_arbitrary_word_rejected(self):
  for address in('0x22528a4','0x2252740'):
   s=copy.deepcopy(self.spec);s['ROM_provider_slots'].append(dict(s['ROM_provider_slots'][-1],address=address))
   with self.subTest(address=address),self.assertRaises(ValueError):self.check(s)
 def test_provider_range_rejected(self):
  s=copy.deepcopy(self.spec);next(f for f in s['functions']if f['name']==NEW15[0x2252744])['start']='0x200728c'
  with self.assertRaises(ValueError):self.check(s)
 def test_wrong_SDK_return_rejected(self):
  d=copy.deepcopy(self.data);d['slots'][75]['C_signature']['return']='int'
  with self.assertRaises(ValueError):self.check(data=d)
 def test_wrong_GC_field_rejected(self):
  d=copy.deepcopy(self.data);d['slots'][75]['remaining_transfer_field']['GC_offset']=124
  with self.assertRaises(ValueError):self.check(data=d)
 def test_wrong_initialization_offset_rejected(self):
  d=copy.deepcopy(self.data);d['slots'][75]['initialization_offset']='0x2c'
  with self.assertRaises(ValueError):self.check(data=d)
 def test_wrong_full_CFG_bytes_rejected(self):
  d=copy.deepcopy(self.data);d['remaining_transfer_native_routines'][NEW15[0x2252744]]['bytes_sha256']='0'*64
  with self.assertRaises(ValueError):self.check(data=d)

if __name__=='__main__':unittest.main()
