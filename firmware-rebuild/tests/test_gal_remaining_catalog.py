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

# Historical ordering before these 15 callbacks. Later releases sort the
# combined table and add further providers. Preserve the original SHA below.
PREDECESSORS=(*range(0x224e994,0x224e9d4,4),*range(0x224eb40,0x224eb7c,4),
 0x2252738,0x225273c,0x2252740,0x225274c,0x225276c,0x2252808,0x225280c,
 0x2252810,0x2252814,0x2252820,0x2252824,0x2252828,0x225282c,0x2252848,
 0x2252864,0x2252870,0x225287c,0x2252880,0x2252888,0x225288c,0x225290c,
 0x2252910,0x2252758,0x2252768,0x225285c,0x2252860,0x22527e8,0x225284c,
 0x2252854,0x2252858,0x225275c,0x2252764,0x22527ec,0x22527fc,0x2252800,
 0x2252840,0x22528f0,0x22528f4,0x2252900,0x2252904,0x2252908,0x225272c,
 0x2252730,0x2252734)
def addresses(rows):return {int(r['address'],16):r for r in rows}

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
  rows=self.check()
  expected=addresses(self.spec['ROM_provider_slots']+self.spec['ROM_audio_API_slots'])
  self.assertEqual(len(expected),133)
  self.assertEqual(set(rows),set(expected))
  self.assertEqual(len(set(rows)&(set(PREDECESSORS)|set(NEW15))),90)
  self.assertEqual({a:r['provider']for a,r in rows.items()if a in NEW15},NEW15)
  for at in NEW15:self.assertEqual(int(rows[at]['native_consumer_proof']['initialized_RAM_address'],16),0x2380000+at-0x225270c)
 def test_all75_predecessor_rows_byte_semantics_unchanged(self):
  catalog=addresses(self.data['slots'])
  self.assertEqual(len(set(PREDECESSORS)),75)
  raw=json.dumps([catalog[k]for k in PREDECESSORS],sort_keys=True,separators=(',',':')).encode()
  self.assertEqual(hashlib.sha256(raw).hexdigest(),'8f4c9568c2700c411a4690d110837de656fc63c14e13b5f3a75c48f08e18f5de')
 def test_inactive_new_providers_do_not_activate_fields(self):
  s=copy.deepcopy(self.spec);names=set(NEW15.values())
  s['functions']=[f for f in s['functions']if f['name']not in names]
  s['ROM_provider_slots']=[r for r in s['ROM_provider_slots']if int(r['address'],16)not in NEW15]
  before=set(self.check())
  remaining=set(self.check(s))
  self.assertEqual(remaining,before-set(NEW15))
  self.assertEqual(len(remaining&set(PREDECESSORS)),75)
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
  d=copy.deepcopy(self.data);addresses(d['slots'])[0x2252744]['C_signature']['return']='int'
  with self.assertRaises(ValueError):self.check(data=d)
 def test_wrong_GC_field_rejected(self):
  d=copy.deepcopy(self.data);addresses(d['slots'])[0x2252744]['remaining_transfer_field']['GC_offset']=124
  with self.assertRaises(ValueError):self.check(data=d)
 def test_wrong_initialization_offset_rejected(self):
  d=copy.deepcopy(self.data);addresses(d['slots'])[0x2252744]['initialization_offset']='0x2c'
  with self.assertRaises(ValueError):self.check(data=d)
 def test_wrong_full_CFG_bytes_rejected(self):
  d=copy.deepcopy(self.data);d['remaining_transfer_native_routines'][NEW15[0x2252744]]['bytes_sha256']='0'*64
  with self.assertRaises(ValueError):self.check(data=d)

if __name__=='__main__':unittest.main()
