"""Host refusal checks only: no fake guest executes/adopts a C module."""
from pathlib import Path
from types import SimpleNamespace
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from initialized_data_state import run_initialized_data
FN={'name':'native_runtime_initialize_data','start':'0x02004772','end':'0x02004794','source':'runtime_initialized_data.c','return':'void'}
class FrontdoorTests(unittest.TestCase):
    def setUp(self):
        def forbidden(*args,**kwargs):raise AssertionError('must reject before any guest IO/execution')
        self.guest=SimpleNamespace(remote=SimpleNamespace(read=forbidden,write=forbidden),run=forbidden)
    def test_missing_C_producer_never_falls_back_to_literal_old_entry(self):
        with self.assertRaisesRegex(ValueError,'exact initialized-data C producer'):
            run_initialized_data(self.guest,{}, {'functions':[]},None,0)
    def test_factory_namespace_cannot_use_a_C_address(self):
        with self.assertRaisesRegex(ValueError,'factory data producer namespace'):
            run_initialized_data(self.guest,{FN['name']:0x2396000},{'functions':[FN]},None,0)
    def test_C_guest_requires_own_declared_module_entry(self):
        for table,module in (({FN['name']:0x2004772},None),
            ({FN['name']:0x2397000},{'symbols':{FN['name']:'0x2396000'}})):
            with self.subTest(table=table),self.assertRaisesRegex(ValueError,'actual per-module C data producer'):
                run_initialized_data(self.guest,table,{'functions':[FN]},module,1)
    def test_role_is_explicit_integer_not_boolean_or_unknown(self):
        for role in (True,False,3,-1,'linked'):
            with self.subTest(role=role),self.assertRaisesRegex(ValueError,'explicit original/linked/moved'):
                run_initialized_data(self.guest,{}, {'functions':[FN]},None,role)
    def test_application_address_cannot_be_admitted_as_product_C(self):
        module={'address':'0x2700000','bytes':64,'symbols':{FN['name']:'0x2700000'}}
        with self.assertRaisesRegex(ValueError,'original per-module code window'):
            run_initialized_data(self.guest,{FN['name']:0x2700000},{'functions':[FN]},module,1)
if __name__=='__main__':unittest.main()
