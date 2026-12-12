"""Invalid late-family metadata must fail before an earlier guest call."""
from pathlib import Path
import sys,tempfile,types,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from test_runtime_families import exercise_families
from test_system_c import additional_GUI_batches
from oracle_provider_aliases import selected_C_provider_symbols

def fixture(name,executed,void=()):
    def exercise(*args):executed.append(name);raise AssertionError('guest execution forbidden')
    return types.SimpleNamespace(FAMILY_FUNCTIONS=(name,),VOID_CONTRACTS=void,
        EXTRA_EXERCISES=(),EXPECTED_COUNTS={'exercise':{'cases':1,'function_calls':1}},exercise=exercise)

class MetadataPreflightTests(unittest.TestCase):
    def test_late_bad_runtime_void_contract_precedes_every_guest_call(self):
        called=[];a=fixture('cpu',called);b=fixture('integer',called,('integer',))
        spec={'functions':[{'name':'cpu','source':'usb_cpu_boundaries.c','return':'void'},
            {'name':'integer','source':'runtime_integer.c','return':'unsigned'}]}
        with patch('test_runtime_families.importlib.import_module',side_effect=[a,b]):
            with self.assertRaisesRegex(ValueError,'runtime void contract'):exercise_families(None,None,None,spec)
        self.assertEqual(called,[])

    def test_late_bad_GUI_void_contract_precedes_every_guest_call(self):
        called=[];a=fixture('window',called);b=fixture('caption',called,('caption',))
        spec={'functions':[{'name':'window','source':'gui_window_classes.c','return':'void'},
            {'name':'caption','source':'gui_caption_pool.c','return':'unsigned'}]}
        with patch('test_system_c.importlib.import_module',side_effect=[a,b]):
            with self.assertRaisesRegex(ValueError,'GUI void contract'):additional_GUI_batches(None,None,None,spec)
        self.assertEqual(called,[])

    def test_metadata_only_needs_no_guest_or_output_directory(self):
        called=[];module=fixture('integer',called)
        spec={'functions':[{'name':'integer','source':'runtime_integer.c','return':'unsigned'}]}
        with patch('test_runtime_families.importlib.import_module',return_value=module):
            result=exercise_families(None,None,None,spec,preflight_only=True)
        self.assertEqual(result['runtime_integer']['subjects'],['integer']);self.assertEqual(called,[])

    def test_native_imports_and_equal_valued_labels_are_not_C_providers(self):
        spec={'functions':[{'name':'actual','cpu_boundary':{'labels':['cpu_label']}}],
            'cpu_support':[{'name':'cpu_support'}]}
        result=selected_C_provider_symbols(spec,{'actual':'0x2396000','cpu_label':'0x2396010','cpu_support':'0x2396020',
            'REF_native_loc':'0x208ae00','settings_hardware_import':'0x208ae00','.recovered_0492':'0x208ae00'})
        self.assertEqual(result,{'actual':0x2396000,'cpu_label':0x2396010,'cpu_support':0x2396020})
        with self.assertRaisesRegex(ValueError,'lacks actual symbols'):selected_C_provider_symbols(spec,{'actual':'0x2396000'})

if __name__=='__main__':unittest.main()
