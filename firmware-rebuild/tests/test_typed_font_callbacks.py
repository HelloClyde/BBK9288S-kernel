"""Exact Font29 positions/producers and caller-side native-provider guards."""
from pathlib import Path
from types import SimpleNamespace
import copy,gzip,json,sys,unittest
FW=Path(__file__).resolve().parents[1];sys.path.insert(0,str(FW/'tools'))
from test_c_recovery import config,STOP
from native_flow import Image
from typed_font_callbacks import catalog,validated_font_operation_slots
from text_rendering_scope import validate,REQUIRED_C_PROVIDERS
from oracle_provider_aliases import original_provider_symbols,selected_C_provider_symbols,expand_provider_aliases

class FontCallbackGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile=json.loads((FW/'profiles/system-c-recovery-9288s.json').read_text())
        cls.body=config.SOURCE.read_bytes()[64:]
        with gzip.open(FW/'build/system-linked/native/opcode-map.json.gz','rt')as f:op=json.load(f)['entries']
        cls.memory=Image(cls.body,0x2000000,0x2000e54,0x2099016,op)
    def check(self,spec):return validated_font_operation_slots(self.body,0x2000000,spec,self.memory)
    def test_actual29_fields_producer_and_consumer_CFGs(self):
        rows=self.check(self.profile);self.assertEqual(len(rows),29)
        self.assertEqual({r['native_consumer_proof']['actual_indirect_consumer_CFGs_verified']for r in rows.values()},{13})
        self.assertEqual(sum(r['table_kind']=='Font_operation_initialization'for r in rows.values()),11)
        self.assertTrue(all(not r['native_consumer_proof']['arbitrary_word_value_classification_used']for r in rows.values()))
    def test_missing_active_field_rejected(self):
        p=copy.deepcopy(self.profile);p['ROM_font_operation_slots'].pop()
        with self.assertRaises(ValueError):self.check(p)
    def test_duplicate_selection_rejected(self):
        p=copy.deepcopy(self.profile);p['ROM_font_operation_slots'].append(p['ROM_font_operation_slots'][0])
        with self.assertRaises(ValueError):self.check(p)
    def test_unknown_equal_width_word_position_rejected(self):
        p=copy.deepcopy(self.profile);p['ROM_font_operation_slots'][0]['address']='0x2252b74'
        with self.assertRaises(ValueError):self.check(p)
    def test_wrong_provider_rejected(self):
        p=copy.deepcopy(self.profile);p['ROM_font_operation_slots'][0]['provider']='native_gui_text_RawWidth'
        with self.assertRaises(ValueError):self.check(p)
    def test_wrong_target_rejected(self):
        p=copy.deepcopy(self.profile);p['ROM_font_operation_slots'][0]['original_target']='0x20327e0'
        with self.assertRaises(ValueError):self.check(p)
    def test_wrong_initialized_RAM_position_rejected(self):
        p=copy.deepcopy(self.profile);p['ROM_font_operation_slots'][0]['initialized_RAM_address']='0x2380440'
        with self.assertRaises(ValueError):self.check(p)
    def test_shifted_original_range_rejected(self):
        p=copy.deepcopy(self.profile);f=next(f for f in p['functions']if f['name']=='native_gui_text_RawCharWidth');f['end']='0x203280a'
        with self.assertRaises(ValueError):self.check(p)
    def test_recovered_provider_with_missing_selector_rejected(self):
        p=copy.deepcopy(self.profile);p.pop('ROM_font_operation_slots')
        with self.assertRaises(ValueError):self.check(p)
    def test_original_body_or_base_change_rejected(self):
        b=bytearray(self.body);b[0]^=1
        with self.assertRaises(ValueError):validated_font_operation_slots(bytes(b),0x2000000,self.profile,self.memory)
        with self.assertRaises(ValueError):validated_font_operation_slots(self.body,0x2000004,self.profile,self.memory)
    def test_each_new_Draw_charset_field_has_exact_ROM_RAM_and_provider(self):
        fields=[r for r in self.profile['ROM_font_operation_slots']if int(r['address'],16)in {0x2252ac4,0x2252ac8,0x2252acc,0x2252af4,0x2252af8,0x2252afc,0x2252b24,0x2252b28,0x2252b2c}]
        self.assertEqual(len(fields),9)
        for row in fields:
            for change in ('initialized_RAM_address','provider','original_target'):
                with self.subTest(slot=row['address'],change=change):
                    p=copy.deepcopy(self.profile);r=next(r for r in p['ROM_font_operation_slots']if r['address']==row['address'])
                    r[change]='native_gui_text_ISONextWord'if change=='provider'and r[change]!='native_gui_text_ISONextWord'else'native_gui_text_DBCSNextWord'if change=='provider'else hex(int(r[change],16)+4)
                    with self.assertRaises(ValueError):self.check(p)
    def test_no_active_font_providers_means_no_new_pointer_changes(self):
        p=copy.deepcopy(self.profile);targets={r['provider']for r in catalog()['slots']};p['functions']=[f for f in p['functions']if f['name']not in targets];p.pop('ROM_font_operation_slots')
        self.assertEqual(self.check(p),{})

class TextCallerMetadataGuards(unittest.TestCase):
    def setUp(self):
        self.spec=json.loads((FW/'profiles/system-c-recovery-9288s.json').read_text())
        self.modules=[None,json.loads((FW/'build/system-linked/C/C-probe.json').read_text()),json.loads((FW/'build/system-moved/C/C-probe.json').read_text())]
        raw=[original_provider_symbols(self.spec)]+[selected_C_provider_symbols(self.spec,{**m['symbols'],**m.get('C_support',{}),**m.get('CPU_labels',{})})for m in self.modules[1:]]
        self.lookup=[expand_provider_aliases(self.spec,r)for r in raw]
        self.guests=[SimpleNamespace(text_rendering_inputs={'profile':self.spec,'module':m,'breakpoints':{STOP,STOP+64}})for m in self.modules]
    def test_actual_modules_and_three_distinct_namespaces(self):self.assertEqual(len(validate(self.guests,self.lookup)),3)
    def test_missing_caller_input_rejected(self):
        del self.guests[1].text_rendering_inputs
        with self.assertRaises(ValueError):validate(self.guests,self.lookup)
    def test_all_kernel_map_native_import_pollution_rejected(self):
        self.lookup[1]['unrecovered_FillBox_import']=0x201d29a
        with self.assertRaises(ValueError):validate(self.guests,self.lookup)
    def test_factory_address_masquerading_as_C_provider_rejected(self):
        self.lookup[1]['native_gui_TextOutLen']=self.lookup[0]['native_gui_TextOutLen']
        with self.assertRaises(ValueError):validate(self.guests,self.lookup)
    def test_STOP_ownership_required(self):
        self.guests[2].text_rendering_inputs['breakpoints']={STOP+64}
        with self.assertRaises(ValueError):validate(self.guests,self.lookup)

if __name__=='__main__':unittest.main()
