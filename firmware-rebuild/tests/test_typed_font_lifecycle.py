import copy,gzip,json,sys,unittest
from pathlib import Path
from types import SimpleNamespace
FW=Path(__file__).resolve().parents[1];sys.path.insert(0,str(FW/'tools'))
from test_c_recovery import config,STOP
from native_flow import Image
from typed_font_lifecycle_callbacks import validated_font_lifecycle_slots
from font_lifecycle_scope import validate_metadata as validate,validate as validate_runtime
from oracle_provider_aliases import original_provider_symbols,selected_C_provider_symbols,expand_provider_aliases
class FontLifecycleGuards(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.spec=json.loads((FW/'profiles/system-c-recovery-9288s.json').read_text());cls.body=config.SOURCE.read_bytes()[64:]
  with gzip.open(FW/'build/system-linked/native/opcode-map.json.gz','rt')as f:op=json.load(f)['entries']
  cls.memory=Image(cls.body,0x2000000,0x2000e54,0x2099016,op)
  kernel=FW/'build/system-linked/kernel-system-C.bin';cls.main=json.loads((kernel.parent/'C/C-probe.json').read_text());cls.moved=json.loads((FW/'build/system-moved/C/C-probe.json').read_text());meta=json.loads(kernel.with_suffix('.json').read_text())
  cls.lookup=[original_provider_symbols(cls.spec),selected_C_provider_symbols(cls.spec,meta['symbols']),selected_C_provider_symbols(cls.spec,{**cls.moved['symbols'],**cls.moved.get('C_support',{}),**cls.moved.get('CPU_labels',{})})];cls.lookup=[expand_provider_aliases(cls.spec,x)for x in cls.lookup]
 def load(self,spec=None):return validated_font_lifecycle_slots(self.body,0x2000000,spec or self.spec,self.memory)
 def contexts(self):
  spec=copy.deepcopy(self.spec);modules=[None,copy.deepcopy(self.main),copy.deepcopy(self.moved)]
  return [SimpleNamespace(font_lifecycle_inputs={'profile':spec,'module':modules[i],'breakpoints':{STOP}})for i in range(3)],copy.deepcopy(self.lookup)
 def test_actual_two_fields_and_full_CFG(self):
  rows=self.load();self.assertEqual(set(rows),{0x2252ac0,0x2252af0,0x2252b20})
  for address,row in rows.items():
      proof=row['native_consumer_proof']
      self.assertEqual(proof['in_native_two_entry_lookup'],address!=0x2252af0)
      self.assertEqual(proof['native_consumer_proven'],address!=0x2252af0)
  self.assertEqual(rows[0x2252af0]['provider'],'native_gui_font_GB2312Matches');self.assertTrue(all(r['native_consumer_proof']['two_entry_lookup_verified']for r in rows.values()))
 def test_all_actual_provider_contexts(self):self.assertEqual(len(validate(*self.contexts())),3)
 def test_offline_shape_admission_cannot_authorize_live_overlapping_guests(self):
  with self.assertRaises(ValueError):validate_runtime(*self.contexts())
 def test_missing_field(self):
  p=copy.deepcopy(self.spec);p['ROM_font_lifecycle_slots'].pop()
  with self.assertRaises(ValueError):self.load(p)
 def test_duplicate_field(self):
  p=copy.deepcopy(self.spec);p['ROM_font_lifecycle_slots'].append(p['ROM_font_lifecycle_slots'][0])
  with self.assertRaises(ValueError):self.load(p)
 def test_unknown_field(self):
  p=copy.deepcopy(self.spec);p['ROM_font_lifecycle_slots'][0]['address']='0x2252ac4'
  with self.assertRaises(ValueError):self.load(p)
 def test_wrong_RAM_position(self):
  p=copy.deepcopy(self.spec);p['ROM_font_lifecycle_slots'][0]['initialized_RAM_address']='0x23803b8'
  with self.assertRaises(ValueError):self.load(p)
 def test_wrong_provider(self):
  p=copy.deepcopy(self.spec);p['ROM_font_lifecycle_slots'][0]['provider']='native_gui_font_GBKMatches'
  with self.assertRaises(ValueError):self.load(p)
 def test_wrong_provider_end(self):
  p=copy.deepcopy(self.spec);next(f for f in p['functions']if f['name']=='native_gui_font_ISOMatches')['end']='0x2031c8a'
  with self.assertRaises(ValueError):self.load(p)
 def test_no_caller_context(self):
  guests,lookup=self.contexts();del guests[0].font_lifecycle_inputs
  with self.assertRaises(ValueError):validate(guests,lookup)
 def test_missing_caller_STOP(self):
  guests,lookup=self.contexts();guests[2].font_lifecycle_inputs['breakpoints']=set()
  with self.assertRaises(ValueError):validate(guests,lookup)
 def test_partial_provider_closure(self):
  guests,lookup=self.contexts();guests[0].font_lifecycle_inputs['profile']['functions']=[f for f in self.spec['functions']if f['name']!='native_gui_font_MatchSBC']
  with self.assertRaises(ValueError):validate(guests,lookup)
 def test_factory_body_in_C_namespace(self):
  guests,lookup=self.contexts();lookup[1]['native_gui_CreateLogFont']=lookup[0]['native_gui_CreateLogFont']
  with self.assertRaises(ValueError):validate(guests,lookup)
 def test_all_kernel_map_pollution(self):
  guests,lookup=self.contexts();lookup[1]['REF_CreateLogFont']=0x20265bc
  with self.assertRaises(ValueError):validate(guests,lookup)
 def test_actual_console_endpoint_binding_and_old_import_are_checked(self):
  for mutation in ('symbol','binding','old_import'):
   with self.subTest(mutation=mutation):
    guests,lookup=self.contexts();spec=guests[0].font_lifecycle_inputs['profile']
    if mutation=='symbol':lookup[1]['native_runtime_printf']=lookup[0]['native_runtime_printf']
    elif mutation=='binding':spec['bindings']['native_gui_font_backend_printf']='native_runtime_fprintf'
    else:spec['imports']['native_gui_font_backend_printf']='0x2096272'
    with self.assertRaises(ValueError):validate(guests,lookup)
 def test_module_overlap(self):
  guests,lookup=self.contexts();guests[1].font_lifecycle_inputs['module']['bytes']=0x400000
  with self.assertRaises(ValueError):validate(guests,lookup)
 def test_same_C_placement_rejected(self):
  guests,lookup=self.contexts();guests[2].font_lifecycle_inputs['module']=copy.deepcopy(self.main);lookup[2]=copy.deepcopy(lookup[1])
  with self.assertRaises(ValueError):validate(guests,lookup)
 def test_raw_source_and_base_rejected(self):
  with self.assertRaises(ValueError):validated_font_lifecycle_slots(self.body,0x2000004,self.spec,self.memory)
  with self.assertRaises(ValueError):validated_font_lifecycle_slots(b'x'+self.body[1:],0x2000000,self.spec,self.memory)
if __name__=='__main__':unittest.main()
