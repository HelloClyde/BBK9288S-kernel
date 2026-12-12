"""Prevent the real one-named-argument stock-sprintf call corruption."""
from pathlib import Path
import copy,sys,unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from native_variadic_abi import SOURCE_SHA256,validate_native_variadic_declarations

class NativeVariadicTests(unittest.TestCase):
    def fixture(self):
        spec={'source_sha256':SOURCE_SHA256,'imports':{'format_boundary':'0x20962b4'},'bindings':{}}
        signature={'return':'int','parameters':['unsigned int','unsigned int'],'variadic':True,'unspecified_parameters':False}
        return spec,{'format_boundary':[{'TU':'caller.c','signature':signature}]}
    def test_two_named_address_arguments_match_actual_native_call_layout(self):
        rows=validate_native_variadic_declarations(*self.fixture())
        self.assertEqual(rows[0]['native_call_contract'],{'destination':'R6','format':'entrySP+4','first_variadic_word':'entrySP+8'})
    def test_wrong_fixed_count_return_variadic_and_multiword_types_rejected(self):
        for key,value in [('parameters',['unsigned int']),('parameters',['unsigned int']*3),
                          ('parameters',['double','unsigned int']),('return','void'),
                          ('variadic',False),('unspecified_parameters',True)]:
            spec,decls=self.fixture();decls['format_boundary'][0]['signature'][key]=value
            with self.subTest(key=key,value=value),self.assertRaisesRegex(ValueError,'two named address arguments'):
                validate_native_variadic_declarations(spec,decls)
    def test_actual_char_pointer_forms_are_explicitly_allowed(self):
        spec,decls=self.fixture();decls['format_boundary'][0]['signature']['parameters']=['char *','const char *']
        self.assertEqual(len(validate_native_variadic_declarations(spec,decls)),1)
    def test_data_binding_with_matching_word_is_not_treated_as_callable(self):
        spec={'source_sha256':SOURCE_SHA256,'bindings':{'resource_word':'0x20962b4'},'imports':{}}
        self.assertEqual(validate_native_variadic_declarations(spec,{}),[])
    def test_missing_callable_declaration_and_wrong_source_rejected(self):
        spec,decls=self.fixture()
        with self.assertRaisesRegex(ValueError,'no actual C declaration'):
            validate_native_variadic_declarations(spec,{})
        spec['source_sha256']='wrong'
        with self.assertRaisesRegex(ValueError,'pinned9288S'):
            validate_native_variadic_declarations(spec,decls)

if __name__=='__main__':unittest.main()
