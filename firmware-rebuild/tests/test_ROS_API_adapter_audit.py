"""Actual linked image API-slot checks, including wrong ordinary-C adapter targets."""
from pathlib import Path
import json,struct,sys,unittest
FW=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(FW/'tools'))
from audit_ros_core import audit_API_slots,BASE,config
from typed_api_adapters import SLOT,HELPER,OWNER

class ROSAPIAdapterAuditTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  built=FW/'build/system-linked'
  if not(built/'kernel-system-C.bin').exists():raise unittest.SkipTest('actual linked image required')
  cls.original=config.SOURCE.read_bytes()[64:];cls.candidate=(built/'kernel-system-C.bin').read_bytes()[64:]
  cls.spec=json.loads((FW/'profiles/system-c-recovery-9288s.json').read_text(encoding='utf8'))
  cls.sub=json.loads((FW/'profiles/subsystems-9288s.json').read_text(encoding='utf8'))
  cls.symbols={n:int(a,16)for n,a in json.loads((built/'kernel-system-C.json').read_text(encoding='utf8'))['symbols'].items()}
 def test_actual_57_ROS_slots_and_exact_TimeSetup_adapter(self):
  rows,ros,_=audit_API_slots(self.original,self.candidate,self.spec,self.sub,self.symbols)
  self.assertEqual(len(ros),57)
  adapters=[r for r in rows if r['ordinary_C_slot_adapter']]
  self.assertEqual(len(adapters),1)
  self.assertEqual((adapters[0]['slot'],adapters[0]['provider'],adapters[0]['owning_original_provider']),(hex(SLOT),HELPER,OWNER))
 def test_TimeSetup_slot_rejects_primary_owner_even_though_it_is_C(self):
  data=bytearray(self.candidate);struct.pack_into('<I',data,SLOT-BASE,self.symbols[OWNER])
  with self.assertRaisesRegex(ValueError,'linked API slot points away.*0x2000a5c'):
   audit_API_slots(self.original,data,self.spec,self.sub,self.symbols)
 def test_other_existing_C_slot_still_rejects_native_fallback(self):
  data=bytearray(self.candidate);at=0x2000a7c
  data[at-BASE:at-BASE+4]=self.original[at-BASE:at-BASE+4]
  with self.assertRaisesRegex(ValueError,'linked API slot points away.*0x2000a7c'):
   audit_API_slots(self.original,data,self.spec,self.sub,self.symbols)
if __name__=='__main__':unittest.main()
