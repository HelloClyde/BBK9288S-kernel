from pathlib import Path
from copy import deepcopy
import hashlib,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from hw_copy_provider_contract import *
class Remote:
 def __init__(self,data):self.data=data
 def read(self,address,size):return self.data[:size]
class Guest:
 def __init__(self,inputs,data):self.hardware_copy_inputs=inputs;self.remote=Remote(data)
class HWProviderContractTests(unittest.TestCase):
 def fixture(self):
  data=bytes(256);pc=0x2396020
  spec={'source_sha256':PIN,'functions':[{'name':NAME,'start':hex(FACTORY),'end':hex(END),'return':'void','source':'gui_hw_copy.c'}]}
  mod={'address':'0x2396000','bytes':256,'sha256':hashlib.sha256(data).hexdigest(),'symbols':{NAME:hex(pc)}}
  return Guest({'profile':spec,'module':mod},data),{NAME:pc}
 def test_actual_module_symbol_and_all_loaded_bytes_are_required(self):
  g,t=self.fixture();self.assertEqual(actual_HW_entry(g,t,1),t[NAME])
  g.remote.data=b'x'*256
  with self.assertRaisesRegex(ValueError,'bytes differ'):actual_HW_entry(g,t,1)
 def test_original_namespace_is_exact(self):
  g,t=self.fixture();g.hardware_copy_inputs['module']=None
  self.assertEqual(actual_HW_entry(g,{NAME:FACTORY},0),FACTORY)
  with self.assertRaises(ValueError):actual_HW_entry(g,t,0)
 def test_stale_symbol_or_wrong_original_contract_rejected(self):
  for kind in ('stale','symbol','range','pin','missing'):
   g,t=self.fixture()
   if kind=='stale':t[NAME]=FACTORY
   elif kind=='symbol':g.hardware_copy_inputs['module']['symbols'][NAME]='0x2396040'
   elif kind=='range':g.hardware_copy_inputs['profile']['functions'][0]['end']='0x2005386'
   elif kind=='pin':g.hardware_copy_inputs['profile']['source_sha256']='0'*64
   else:del g.hardware_copy_inputs['module']
   with self.subTest(kind=kind),self.assertRaises(ValueError):actual_HW_entry(g,t,1)
 def test_C_symbol_without_caller_metadata_is_rejected(self):
  with self.assertRaises(ValueError):actual_HW_entry(object(),{NAME:0x2396020},1)
 def test_legacy_unrecovered_boundary_remains_explicit(self):
  self.assertEqual(actual_HW_entry(object(),{},0),FACTORY)
if __name__=='__main__':unittest.main()
