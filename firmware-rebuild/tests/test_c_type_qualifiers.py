"""Real Clang nested typedef qualifiers; no image, guest or private paths."""
from pathlib import Path
import re, subprocess, sys, tempfile, unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from link_c_module import config
from c_type_introspection import parse_one
from clang_semantic_types import semantic_type, render
COMPILER = config.TOOLCHAIN / 'clang.exe'

class SemanticQualifiers(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix='bbk-c-type-qualifiers-')
        cls.cache = Path(cls.temporary.name).resolve()
        assert cls.cache.parent == Path(tempfile.gettempdir()).resolve()
        cls.source = Path(__file__).resolve().parent / 'fixtures/typedef_pointer_qualifiers.c'
        cls.parsed = parse_one(cls.source, cls.cache, False)
        cls.fields = {f['name']: f['type'] for f in cls.parsed['record_types']['struct Table']['fields']}

    def compile(self, source, label, success=True):
        path = self.cache / (label + '.c')
        path.write_bytes(source.encode())
        result = subprocess.run([str(COMPILER), '--target=s1c33-none-elf', '-ffreestanding', '-fsyntax-only', '-Wall', '-Wextra', '-Werror', str(path)], capture_output=True, text=True)
        path.with_suffix('.log').write_text(result.stdout + result.stderr)
        self.assertEqual(result.returncode == 0, success, (label, result.stderr))

    def test_nested_pointer_alias_top_const_is_not_pointee_const(self):
        self.assertEqual(self.fields['mutable'], 'int ( * ) ( struct Info * )')
        self.assertEqual(self.fields['fixed_alias'], self.fields['mutable'])
        self.assertEqual(self.fields['literal_top_const'], self.fields['mutable'])
        self.assertEqual(self.fields['qualified'], self.fields['mutable'])
        self.assertEqual(self.fields['restricted'], self.fields['mutable'])
        self.assertEqual(self.fields['readonly'], 'int ( * ) ( const struct Info * )')

    def test_qualified_pointer_field_and_function_parameter(self):
        self.assertEqual(self.fields['const_field'], 'struct Info * const')
        self.assertEqual(self.fields['callback'], 'int ( * const ) ( struct Info * )')
        self.assertEqual(self.fields['take_function'], 'int ( * ) ( int ( * ) ( struct Info * ) )')

    def test_array_qualification_stays_on_element(self):
        self.assertEqual(self.fields['array'], 'const int [ 4 ]')

    def test_array_decay_and_returned_pointer_keep_correct_depth(self):
        self.assertEqual(self.fields['take_array'], 'int ( * ) ( struct Info * const * )')
        self.assertEqual(self.fields['return_pointer'], 'struct Info * ( * ) ( struct Info * )')
        self.assertEqual(self.fields['pointee_volatile'], 'int ( * ) ( volatile struct Info * )')

    def test_returned_callback_and_variadic_declarators(self):
        self.assertEqual(self.fields['get_callback'], 'int ( * ( * ) ( int ) ) ( struct Info * )')
        self.assertEqual(self.fields['set_callback'], 'int ( * ( * ) ( int , int ( * ) ( struct Info * ) ) ) ( struct Info * )')
        self.assertEqual(self.fields['variadic'], 'int ( * ) ( struct Info * , ... )')
        result = next((d for d in self.parsed['declarations'] if d['name'] == 'returns_callback'))
        self.assertEqual(result['signature']['return'], 'int ( * ) ( struct Info * )')

    def test_all_emitted_field_types_compile_as_actual_Clang_compatible(self):
        source = '#include "' + str(self.source).replace('\\', '/') + '"\n'
        for name, type_ in self.fields.items():
            source += '_Static_assert(__builtin_types_compatible_p(__typeof__(((struct Table*)0)->' + name + '),' + type_ + '),"' + name + '");\n'
        self.compile(source, 'all-emitted-fields')

    def test_bidirectional_mutable_and_readonly_Clang_contracts(self):
        source = '#include "' + str(self.source).replace('\\', '/') + '"\n'
        source += 'int mutable_provider(struct Info*);\nint readonly_provider(const struct Info*);\n_Static_assert(__builtin_types_compatible_p(__typeof__(&mutable_provider),__typeof__(((struct Table*)0)->mutable)),"mutable positive");\n_Static_assert(!__builtin_types_compatible_p(__typeof__(&readonly_provider),__typeof__(((struct Table*)0)->mutable)),"mutable negative");\n_Static_assert(__builtin_types_compatible_p(__typeof__(&readonly_provider),__typeof__(((struct Table*)0)->readonly)),"readonly positive");\n_Static_assert(!__builtin_types_compatible_p(__typeof__(&mutable_provider),__typeof__(((struct Table*)0)->readonly)),"readonly negative");\n_Static_assert(!__builtin_types_compatible_p(unsigned(*)(struct Info*),__typeof__(((struct Table*)0)->mutable)),"same width signedness rejected");\n_Static_assert(__builtin_types_compatible_p(__typeof__(&returns_callback),__typeof__(((struct Table*)0)->get_callback)),"returned callback");\n'
        self.compile(source, 'bidirectional-contracts')

    def test_wrong_const_pointee_is_actually_rejected_by_Clang(self):
        self.compile('#include "' + str(self.source).replace('\\', '/') + '"\n_Static_assert(__builtin_types_compatible_p(__typeof__(((struct Table*)0)->mutable),int(*)(const struct Info*)),"wrong");\n', 'negative-const-pointee', False)

    def test_missing_const_pointee_is_actually_rejected_by_Clang(self):
        self.compile('#include "' + str(self.source).replace('\\', '/') + '"\n_Static_assert(__builtin_types_compatible_p(__typeof__(((struct Table*)0)->readonly),int(*)(struct Info*)),"wrong");\n', 'negative-mutable-pointee', False)

    def test_unknown_semantic_nodes_fail_closed(self):
        with self.assertRaisesRegex(ValueError, 'unsupported semantic'):
            semantic_type({'kind': 'MadeUpABIType', 'type': {'qualType': 'int'}})

    def test_nondefault_calling_convention_fails_closed(self):
        with self.assertRaisesRegex(ValueError, 'unproved function type convention'):
            semantic_type({'kind': 'FunctionProtoType', 'cc': 'stdcall', 'inner': [{'kind': 'BuiltinType', 'type': {'qualType': 'int'}}]})

    def test_different_integer_signedness_is_not_collapsed(self):
        self.assertNotEqual(render(semantic_type({'kind': 'BuiltinType', 'type': {'qualType': 'int'}})), render(semantic_type({'kind': 'BuiltinType', 'type': {'qualType': 'unsigned int'}})))

    @classmethod
    def tearDownClass(cls):
        assert cls.cache.parent == Path(tempfile.gettempdir()).resolve()
        cls.temporary.cleanup()
if __name__ == '__main__':
    unittest.main()
