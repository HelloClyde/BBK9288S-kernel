"""Reject stale code and wrong actual C ABI roles before touching any guest."""
from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from format_provider_scope import PRIMARY,WORDS,CORE,FACTORY,FACTORY_CORE,actual_format_contract,remove_old_format_fixture

class FormatProviderScopeTests(unittest.TestCase):
    def namespace(self):return {PRIMARY:0x23b0000,WORDS:0x23b1000,CORE:0x23b2000,
                               'time_backend_format':0x23b0000,'resource_backend_format':0x23b0000,'settings_backend_sprintf':0x23b1000,
                               'native_launcher_backend_format':0x23b1000}
    def test_factory_identity_and_absent_legacy_namespace(self):
        self.assertIsNone(actual_format_contract({},0))
        c=actual_format_contract({PRIMARY:FACTORY,WORDS:FACTORY,CORE:FACTORY_CORE},0)
        self.assertEqual(c['words'],FACTORY)
    def test_char_and_word_source_roles_are_not_interchangeable(self):
        row=self.namespace();self.assertNotEqual(actual_format_contract(row,1)['primary'],row[WORDS])
        for alias in ('time_backend_format','resource_backend_format','settings_backend_sprintf','native_launcher_backend_format'):
            wrong=dict(row);wrong[alias]=row[WORDS]if alias in ('time_backend_format','resource_backend_format')else row[PRIMARY]
            with self.subTest(alias=alias),self.assertRaisesRegex(ValueError,'wrong C type role'):
                actual_format_contract(wrong,1)
    def test_partial_duplicate_and_stale_C_endpoints_are_rejected(self):
        row=self.namespace()
        for bad in ({PRIMARY:row[PRIMARY]},dict(row,**{WORDS:row[PRIMARY]}),dict(row,**{PRIMARY:FACTORY})):
            with self.assertRaises(ValueError):actual_format_contract(bad,1)
    def test_only_old_formatter_fixture_is_removed_and_C_replacement_rejected(self):
        contract=actual_format_contract(self.namespace(),1);other=object();handlers={FACTORY:object(),123:other}
        self.assertTrue(remove_old_format_fixture(handlers,contract));self.assertEqual(handlers,{123:other})
        with self.assertRaises(ValueError):remove_old_format_fixture({contract['words']:object()},contract)
if __name__=='__main__':unittest.main()
