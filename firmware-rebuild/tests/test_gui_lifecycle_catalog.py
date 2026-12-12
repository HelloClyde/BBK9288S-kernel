"""Exact field/producer guards for GUI VBF and IAL callbacks."""
from pathlib import Path
import copy,gzip,json,sys,unittest
from dataclasses import replace
F=Path(__file__).resolve().parents[1];sys.path.insert(0,str(F/'tools'));sys.path.insert(0,str(F.parent/'firmware-rebuild/tools'))
import config
from native_flow import Image
import typed_gui_lifecycle_callbacks as typed
class GuiLifecycleCatalog(unittest.TestCase):
 @classmethod
 def setUpClass(c):
  c.body=config.SOURCE.read_bytes()[64:];c.spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text())
  with gzip.open(F/'build/system-linked/native/opcode-map.json.gz','rt')as f:c.op=json.load(f)['entries']
 def image(self):return Image(self.body,0x2000000,0x2000e54,0x2099016,self.op)
 def check(self,spec=None,image=None):return typed.validated_gui_lifecycle_slots(self.body,0x2000000,self.spec if spec is None else spec,self.image()if image is None else image)
 def test_actual12_complete_CFG_and_copy(self):
  rows=self.check();self.assertEqual(len(rows),12);self.assertEqual(sum(r['table_kind']=='VBF_operation_initialization'for r in rows.values()),11)
 def test_missing_active_field_rejected(self):
  s=copy.deepcopy(self.spec);s['ROM_gui_lifecycle_slots'].pop()
  with self.assertRaisesRegex(ValueError,'all active'):self.check(s)
 def test_duplicate_rejected(self):
  s=copy.deepcopy(self.spec);s['ROM_gui_lifecycle_slots'].append(copy.deepcopy(s['ROM_gui_lifecycle_slots'][0]))
  with self.assertRaisesRegex(ValueError,'duplicate'):self.check(s)
 def test_equal_target_at_arbitrary_word_rejected(self):
  s=copy.deepcopy(self.spec);s['ROM_gui_lifecycle_slots'][0]['address']='0x2252cb4'
  with self.assertRaisesRegex(ValueError,'unknown'):self.check(s)
 def test_wrong_RAM_copy_field_rejected(self):
  s=copy.deepcopy(self.spec);s['ROM_gui_lifecycle_slots'][0]['initialized_RAM_address']='0x23805b0'
  with self.assertRaisesRegex(ValueError,'RAM differs'):self.check(s)
 def test_original_range_end_rejected(self):
  s=copy.deepcopy(self.spec);next(f for f in s['functions']if f['name']=='native_gui_vbf_CharWidth')['end']='0x2033288'
  with self.assertRaisesRegex(ValueError,'range'):self.check(s)
 def test_IAL_real_non_delayed_CALL_verified(self):
  im=self.image();i=im.decode(0x2036ba6);im.cache[i.address]=replace(i,word=0x704,text='call.d %r4')
  with self.assertRaisesRegex(ValueError,'instruction/EXT'):self.check(image=im)
 def test_VBF88_store_verified(self):
  im=self.image();i=im.decode(0x20334b0);im.cache[i.address]=replace(i,ext=(92,))
  with self.assertRaisesRegex(ValueError,'instruction/EXT'):self.check(image=im)
if __name__=='__main__':unittest.main()
