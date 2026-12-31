"""SDK PFUN selection/types and actual C-registry object-field boundaries."""
from pathlib import Path
import copy, gzip, json, struct, sys, tempfile, unittest
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'firmware-rebuild/tools'))
from legacy_sources import flat_sources
from link_c_module import config
from native_flow import Image
import typed_builtin_apps as builtin

class BuiltinAppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = config.SOURCE.read_bytes()[64:]
        built = ROOT/'firmware-rebuild/build/system-linked'
        with gzip.open(built/'native/opcode-map.json.gz', 'rt', encoding='utf-8') as stream:
            opcodes = json.load(stream)['entries']
        cls.memory = Image(cls.body, 0x2000000, 0x2000e54, 0x2099016, opcodes)
        cls.built = built
        cls.row = {'address': '0x21e875c', 'original_target': '0x205fae6',
                   'original_symbol': 'native_system_settings', 'provider': 'test_builtin_entry',
                   'registry_index': 13, 'kind': 'builtin_AppEntry_PFUN'}
    def profile(self):
        # A test-only ABI probe is not counted as firmware C recovery.
        return {'source_sha256': builtin.SOURCE_SHA256,
            'functions': [{'name': 'test_builtin_entry', 'source': 'entry.c',
                           'start': '0x205fae6', 'end': '0x205fb4a'}],
            'ROM_builtin_app_slots': [copy.deepcopy(self.row)]}
    def slots(self, spec=None, body=None):
        return builtin.validated_builtin_slots(self.body if body is None else body, 0x2000000,
                                               spec or self.profile(), self.memory)
    def test_exact_record13_entry_is_separate_from_CALL_callbacks(self):
        rows = self.slots()
        self.assertEqual(set(rows), {0x21e875c})
        row = rows[0x21e875c]
        self.assertEqual(row['field_offset'], 4)
        self.assertEqual(row['PFUN_C_signature'], builtin.PFUN)
        self.assertNotIn('provider', row)
        self.assertEqual(row['builtin_app_provider'], 'test_builtin_entry')
    def test_inactive_registry_keeps_API_only_validator_contract(self):
        self.assertEqual(builtin.validated_builtin_slots(b'', 0x2000000,
            {'source_sha256': builtin.SOURCE_SHA256, 'functions': []}, None), {})
    def test_active_provider_cannot_leave_its_old_PFUN_selected(self):
        spec = self.profile();spec['ROM_builtin_app_slots'] = []
        with self.assertRaisesRegex(ValueError, 'missing active'):
            self.slots(spec)
    def test_only_exact_PFUN_field_and_known_record_metadata_are_allowed(self):
        for key, value in [('address', '0x21e8758'), ('address', '0x217c90c'),
                           ('original_target', '0x205fae8'), ('provider', 'different'),
                           ('registry_index', 14), ('original_symbol', 'native_resource_manager')]:
            with self.subTest(key=key, value=value):
                spec = self.profile();spec['ROM_builtin_app_slots'][0][key] = value
                with self.assertRaisesRegex(ValueError, 'exact active PFUN field'):
                    self.slots(spec)
    def test_duplicate_interior_and_changed_input_are_rejected(self):
        spec = self.profile();spec['ROM_builtin_app_slots'] *= 2
        with self.assertRaisesRegex(ValueError, 'exact active PFUN field'):
            self.slots(spec)
        spec = self.profile();spec['functions'][0]['start'] = '0x205fae4'
        with self.assertRaisesRegex(ValueError, 'provider interior'):
            self.slots(spec)
        damaged = bytearray(self.body);damaged[0x21e875c-0x2000000] ^= 1
        with self.assertRaisesRegex(ValueError, 'exact original body'):
            self.slots(body=bytes(damaged))
    def test_same_width_wrong_C_signatures_and_naked_body_are_rejected(self):
        probes = ['unsigned test_builtin_entry(int x){return x;}',
                  'int test_builtin_entry(unsigned x){return x;}',
                  'int test_builtin_entry(void){return 0;}',
                  'int test_builtin_entry(int x,...){return x;}',
                  '__attribute__((naked)) int test_builtin_entry(int x){__asm__("ret");}']
        for source in probes:
            with self.subTest(source=source), tempfile.TemporaryDirectory(prefix='builtin-type-negative-') as directory:
                root = Path(directory);(root/'entry.c').write_text(source+'\n', encoding='utf-8')
                with self.assertRaisesRegex(ValueError, r'ordinary actual int\(int\)'):
                    builtin.validate_builtin_C_contracts(self.profile(), self.slots(), root, root/'types')
    def test_actual_int_int_definition_is_accepted_without_ABI_erasure(self):
        with tempfile.TemporaryDirectory(prefix='builtin-type-positive-') as directory:
            root = Path(directory);(root/'entry.c').write_text('int test_builtin_entry(int x){return x;}\n', encoding='utf-8')
            rows = builtin.validate_builtin_C_contracts(self.profile(), self.slots(), root, root/'types')
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]['actual_C_signature'], builtin.PFUN)
    def test_real_C_registry_has19_typed_symbol_relocations_and_preserves_data(self):
        meta = json.loads((self.built/'kernel-system-C.json').read_text(encoding='utf-8'))
        found = {n: int(at, 16) for n, at in meta['symbols'].items()}
        body = (self.built/'kernel-system-C.bin').read_bytes()[64:]
        spec = json.loads((ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json').read_text(encoding='utf-8'))
        slots = builtin.validated_builtin_slots(self.body, 0x2000000, spec, self.memory)
        result = builtin.verify_builtin_C_registry(self.body, 0x2000000, spec, slots,
            flat_sources(ROOT/'firmware-rebuild/src'), self.built, found, body)
        self.assertEqual(result['records'], 19)
        self.assertEqual(result['recovered_C_entries'], len(slots))
        damaged = bytearray(body);damaged[0x21e8758-0x2000000+308] ^= 1
        with self.assertRaisesRegex(ValueError, 'non-PFUN record bytes'):
            builtin.verify_builtin_C_registry(self.body, 0x2000000, spec, slots,
                flat_sources(ROOT/'firmware-rebuild/src'), self.built, found, bytes(damaged))
    def test_active_registry_alias_and_linked_field_cannot_keep_old_body(self):
        meta = json.loads((self.built/'kernel-system-C.json').read_text(encoding='utf-8'))
        found = {n: int(at, 16) for n, at in meta['symbols'].items()}
        body = (self.built/'kernel-system-C.bin').read_bytes()[64:]
        spec, slots = self.profile(), self.slots()
        # Test-only address-map fixture: first reject the old symbol alias,
        # then independently reject an old field with the alias corrected.
        found['test_builtin_entry'] = 0x2396000
        with self.assertRaisesRegex(ValueError, 'symbol alias'):
            builtin.verify_builtin_C_registry(self.body, 0x2000000, spec, slots,
                flat_sources(ROOT/'firmware-rebuild/src'), self.built, found, body)
        found['native_system_settings'] = found['test_builtin_entry']
        with self.assertRaisesRegex(ValueError, 'PFUN does not reach'):
            builtin.verify_builtin_C_registry(self.body, 0x2000000, spec, slots,
                flat_sources(ROOT/'firmware-rebuild/src'), self.built, found, body)

if __name__ == '__main__':
    unittest.main()
