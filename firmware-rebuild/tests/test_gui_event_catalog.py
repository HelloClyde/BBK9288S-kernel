"""Reject foreign IAL fields, copy offsets and altered real CALL/idle ABI."""
from pathlib import Path
from dataclasses import replace
import copy,gzip,json,sys,unittest
F=Path(__file__).resolve().parents[1];sys.path.insert(0,str(F/'tools'))
from test_c_recovery import config
from native_flow import Image
import typed_gui_event_callbacks as typed

class EventCatalogTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.body=config.SOURCE.read_bytes()[64:]
  cls.spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text(encoding='utf8'))
  with gzip.open(F/'build/system-linked/native/opcode-map.json.gz','rt')as stream:cls.op=json.load(stream)['entries']
 def memory(self):return Image(self.body,0x2000000,0x2000e54,0x2099016,self.op)
 def check(self,spec=None,memory=None):return typed.validated_gui_event_slots(self.body,0x2000000,self.spec if spec is None else spec,self.memory()if memory is None else memory)
 def test_all_thirteen_exact_ROM_RAM_IAL_fields(self):
  rows=self.check();self.assertEqual(set(rows),set(range(0x225277c,0x22527b4,4))-{0x22527a0})
  for at,row in rows.items():
   p=row['native_consumer_proof'];self.assertEqual(int(p['initialized_RAM_address'],0),0x2380000+at-0x225270c)
   self.assertTrue(p['IAL_producer_and_indirect_consumers_complete_CFG_verified'])
   self.assertFalse(p['arbitrary_word_value_classification_used'])
 def test_missing_active_field_rejected(self):
  s=copy.deepcopy(self.spec);s['ROM_gui_event_slots'].pop()
  with self.assertRaisesRegex(ValueError,'all active'):self.check(s)
 def test_duplicate_rejected(self):
  s=copy.deepcopy(self.spec);s['ROM_gui_event_slots'].append(copy.deepcopy(s['ROM_gui_event_slots'][0]))
  with self.assertRaisesRegex(ValueError,'duplicate'):self.check(s)
 def test_equal_code_word_at_an_unqualified_field_rejected(self):
  s=copy.deepcopy(self.spec);s['ROM_gui_event_slots'][0]['address']='0x22527b4'
  with self.assertRaisesRegex(ValueError,'unknown'):self.check(s)
 def test_wrong_initialized_copy_destination_rejected(self):
  s=copy.deepcopy(self.spec);s['ROM_gui_event_slots'][0]['initialized_RAM_address']='0x2380074'
  with self.assertRaisesRegex(ValueError,'RAM differs'):self.check(s)
 def test_another_C_provider_is_not_the_field_owner(self):
  s=copy.deepcopy(self.spec);s['ROM_gui_event_slots'][0]['provider']='native_gui_event_Enqueue'
  with self.assertRaisesRegex(ValueError,'selection'):self.check(s)
 def test_provider_return_type_cannot_be_redeclared(self):
  s=copy.deepcopy(self.spec);n=s['ROM_gui_event_slots'][0]['provider'];next(r for r in s['functions']if r['name']==n)['return']='void'
  with self.assertRaisesRegex(ValueError,'return differs'):self.check(s)
 def test_delayed_IAL_CALL_cannot_be_replaced_by_plain_CALL(self):
  m=self.memory();i=m.decode(0x20374b6);m.cache[i.address]=replace(i,word=0x604,text='call %r4')
  with self.assertRaises(ValueError):self.check(memory=m)
 def test_GetMessage_pointer_argument_instruction_is_verified(self):
  m=self.memory();i=m.decode(0x2037a60);m.cache[i.address]=replace(i,word=0x2e17,text='ld.w %r7, %r1')
  with self.assertRaises(ValueError):self.check(memory=m)
 def test_GetMessage_delayed_idle_CALL_is_verified(self):
  m=self.memory();i=m.decode(0x2037a62);m.cache[i.address]=replace(i,word=0x604,text='call %r4')
  with self.assertRaises(ValueError):self.check(memory=m)

if __name__=='__main__':unittest.main()
