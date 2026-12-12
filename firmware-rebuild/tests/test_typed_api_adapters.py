"""Reject shifted slots, wrong source roles, and equal-width wrong C types."""
from pathlib import Path
import copy,json,sys,tempfile,unittest
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from typed_api_adapters import selected_API_adapters,ordinary_C_support,validate_API_adapter_C_types,SELECTION,SUPPORT,SLOT

class TimeAdapterTests(unittest.TestCase):
    def setUp(self):
        self.spec=json.loads((ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json').read_text(encoding='utf8'))
        self.api=json.loads((ROOT/'firmware-rebuild/profiles/subsystems-9288s.json').read_text(encoding='utf8'))
    def test_exact_separate_support_role(self):
        rows=selected_API_adapters(self.spec,self.api)
        self.assertEqual(rows,{SLOT:SELECTION})
        self.assertEqual(ordinary_C_support(self.spec)[SUPPORT['name']],SUPPORT)
        self.assertNotIn(SUPPORT['name'],{f['name']for f in self.spec['functions']})
    def test_shifted_slot_or_other_provider_is_rejected(self):
        for key,value in [('address',hex(SLOT+4)),('provider','native_time_settings'),('index',461),('original_target','0x206b0fc')]:
            candidate=copy.deepcopy(self.spec);candidate['ROM_API_slot_adapters'][0][key]=value
            with self.assertRaises(ValueError):selected_API_adapters(candidate,self.api)
    def test_active_primary_requires_its_exact_adapter_selection(self):
        for key in ('C_support','ROM_API_slot_adapters'):
            candidate=copy.deepcopy(self.spec);candidate.pop(key)
            with self.assertRaises(ValueError):selected_API_adapters(candidate,self.api)
    def test_helper_cannot_be_numeric_import_or_fake_original_entry(self):
        candidate=copy.deepcopy(self.spec);candidate['imports'][SUPPORT['name']]='0x206b0fa'
        with self.assertRaises(ValueError):ordinary_C_support(candidate)
        candidate=copy.deepcopy(self.spec);candidate['functions'].append({'name':SUPPORT['name'],'source':'time_application.c','start':'0x206b0fa','end':'0x206b226'})
        with self.assertRaises(ValueError):ordinary_C_support(candidate)
    def test_actual_table_and_source_identity_are_strict(self):
        for mutator in (lambda x:x.update(source_sha256='0'*64),lambda x:next(t for t in x['api_tables']if t['id']=='gui')['entries'][462].update(offset='0x73c')):
            api=copy.deepcopy(self.api);mutator(api)
            with self.assertRaises(ValueError):selected_API_adapters(self.spec,api)
    def test_equal_width_wrong_function_types_fail_actual_compiler_AST(self):
        selections=selected_API_adapters(self.spec,self.api)
        with tempfile.TemporaryDirectory(prefix='Time40-actual-C-adapter-types-')as folder:
            source=Path(folder);profile=copy.deepcopy(self.spec)
            owner=next(f for f in profile['functions']if f['name']=='native_time_settings');owner['source']='time_application.c'
            p=source/'time_application.c'
            for primary,adapter,valid in [('int p','void',True),('int p','int unused',False),('void','void',False)]:
                arg='p'if primary=='int p'else'0'
                p.write_text('int native_time_settings('+primary+'){return '+arg+';}\nint native_time_settings_API('+adapter+'){return native_time_settings('+('0'if primary=='int p'else'')+');}\n',encoding='utf8')
                if valid:
                    rows=validate_API_adapter_C_types(profile,selections,source,source/'ast-valid')
                    self.assertEqual(rows[0]['actual_C_signature']['parameters'],[])
                    self.assertEqual(rows[0]['primary_C_signature']['parameters'],['int'])
                else:
                    with self.assertRaises(ValueError):validate_API_adapter_C_types(profile,selections,source,source/('ast-bad-'+str(primary)))

if __name__=='__main__':unittest.main()
