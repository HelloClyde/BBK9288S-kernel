"""Shared aggregate declarations, helper identities, and lazy metadata inputs."""
from pathlib import Path
import copy,importlib,json,subprocess,sys,tempfile,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
import source_tree
from link_c_module import config
from native_api_registry import public_contracts
from typed_C_support import ordinary_C_support,TIME,RTC,FORMAT,USB_READ,USB_WRITE
from oracle_provider_aliases import original_provider_symbols,expand_provider_aliases
class SharedRTCTypes(unittest.TestCase):
    def setUp(self):
        self.FW=ROOT/'firmware-rebuild';self.spec=json.loads((self.FW/'profiles/system-c-recovery-9288s.json').read_text(encoding='utf8'))
    def test_actual_generated_header_has_complete_by_value_types_without_FN_pollution(self):
        api=json.loads((self.FW/'profiles/subsystems-9288s.json').read_text(encoding='utf8'))
        setter=next(e['symbol']for t in api['api_tables']for e in t['entries']if int(e['address'],16)==0x2004ec0)
        getter=next(e['symbol']for t in api['api_tables']for e in t['entries']if int(e['address'],16)==0x2004f34)
        with tempfile.TemporaryDirectory(prefix='RTC-public-types-')as folder:
            source=Path(folder)/'probe.c';source.write_text('#include "native_recovered_api_prototypes.h"\n#ifdef FN\n#error leaked_private_FN\n#endif\n'
              '_Static_assert(sizeof(time_settings_rtc_time)==8 && sizeof(time_settings_rtc_date)==6,"real complete source aliases");\n'
              '_Static_assert(__builtin_types_compatible_p(__typeof__(&'+setter+'),void(*)(time_settings_rtc_time,time_settings_rtc_date)),"actual setter");\n'
              '_Static_assert(__builtin_types_compatible_p(__typeof__(&'+getter+'),void(*)(time_settings_rtc_time*,time_settings_rtc_date*)),"actual getter");\n'
              '#define FN(n) __attribute__((section(".another_" #n)))\n',encoding='utf8')
            p=subprocess.run([str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Werror','-fsyntax-only',
                *source_tree.sources(self.FW/'src').includes,'-I',str(self.FW/'build/system-linked'),str(source)],capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr)
    def test_shared_type_header_path_and_duplicates_rejected(self):
        with tempfile.TemporaryDirectory(prefix='RTC-type-header-negative-')as folder:
            for headers in (['../src/time_settings_rtc_types.h'],['time_settings_rtc_types.h']*2,['does-not-exist.h']):
                with self.assertRaises(ValueError):public_contracts(self.FW/'src',Path(folder),headers)
    def test_two_nonentry_roles_project_original_endpoints_and_bind_actual_C(self):
        support=ordinary_C_support(self.spec);expected={TIME['name'],RTC['name']}
        for role in (FORMAT,USB_READ,USB_WRITE):
            if any(f['name']==role['owner']for f in self.spec['functions']):expected.add(role['name'])
        self.assertEqual(set(support),expected)
        original=expand_provider_aliases(self.spec,original_provider_symbols(self.spec))
        self.assertEqual(original[TIME['name']],0x206b0fa);self.assertEqual(original[RTC['name']],0x2004f34)
        self.assertNotIn('native_rtc_read_calendar',original)
        self.assertEqual(original[RTC['name']],original[RTC['owner']])
        module=json.loads((self.FW/'build/system-linked/C/C-probe.json').read_text(encoding='utf8'))
        actual=expand_provider_aliases(self.spec,{n:int(v,16)for n,v in {**module['symbols'],**module['C_support']}.items()})
        self.assertNotIn('native_rtc_read_calendar',actual)
        self.assertEqual(actual[RTC['name']],int(module['C_support'][RTC['name']],16))
        self.assertNotEqual(actual['native_rtc_read_calendar_words'],actual['native_rtc_GetCurrDateTime'])
        if FORMAT['name']in support:
            self.assertEqual(original[FORMAT['name']],0x20962b4)
            self.assertNotIn('settings_backend_sprintf',actual)
            self.assertEqual(actual[FORMAT['name']],int(module['C_support'][FORMAT['name']],16))
            self.assertNotEqual(actual[FORMAT['name']],actual[FORMAT['owner']])
        self.assertFalse(set(support)&{f['name']for f in self.spec['functions']})
    def test_missing_or_unverified_helper_role_rejected(self):
        for kind in ('missing','wrong-role','numeric-import'):
            spec=copy.deepcopy(self.spec)
            if kind=='missing':spec['C_support']=[r for r in spec['C_support']if r['name']!=RTC['name']]
            elif kind=='wrong-role':next(r for r in spec['C_support']if r['name']==RTC['name'])['role']='opaque-native-wrapper'
            else:spec['imports'][RTC['name']]='0x2004f34'
            with self.assertRaises(ValueError):ordinary_C_support(spec)
    def test_metadata_import_does_not_read_guest_opcode_cache(self):
        import rtc_driver_oracle_common as common
        with patch('gzip.open',side_effect=AssertionError('metadata imported a runtime opcode cache')):
            importlib.reload(common)
        self.assertIsNone(common._OP)
if __name__=='__main__':unittest.main()
