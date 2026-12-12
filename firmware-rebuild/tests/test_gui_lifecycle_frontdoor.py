from pathlib import Path
import copy,json,sys,types,unittest
F=Path(__file__).resolve().parents[1];sys.path.insert(0,str(F/'tools'))
from test_runtime_families import exercise_families
from runtime_family_guest_scope import family_input_context_attribute,hardware_family_disposal_required
import test_runtime_gui_lifecycle as family
class GuiLifecycleFrontdoor(unittest.TestCase):
 @classmethod
 def setUpClass(c):c.spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text())
 def preflight(self,spec=None):return exercise_families(None,None,None,self.spec if spec is None else spec,only={'native_gui_InitGUI'},preflight_only=True)
 def test_complete58_direct_subjects_plus_real_text_consumer(self):
  self.assertEqual(len(family.REQUIRED_SUBJECT_COVERAGE),58);self.assertEqual(len(set(family.REQUIRED_SUBJECT_COVERAGE)),58)
  self.assertEqual(set(family.FAMILY_FUNCTIONS)-set(family.REQUIRED_SUBJECT_COVERAGE),{'native_gui_TextOutLen'})
  self.assertEqual(set(self.preflight()),{'GUI_lifecycle58'})
 def test_missing_actual_subject_rejected_before_guest(self):
  s=copy.deepcopy(self.spec);s['functions']=[f for f in s['functions']if f['name']!='native_gui_InitGUI']
  with self.assertRaisesRegex(ValueError,'missing runtime C providers'):self.preflight(s)
 def test_void_contract_rejected_before_guest(self):
  s=copy.deepcopy(self.spec);next(f for f in s['functions']if f['name']=='native_gui_TerminateGUI')['return']='unsigned'
  with self.assertRaisesRegex(ValueError,'void contract'):self.preflight(s)
 def test_partial_source_family_rejected_before_guest(self):
  s=copy.deepcopy(self.spec);s['functions']=[f for f in s['functions']if f['source']!='gui_lifecycle_vbf.c']
  with self.assertRaisesRegex(ValueError,'partially integrated runtime family'):self.preflight(s)
 def test_context_requires_fresh_disposed_family(self):
  self.assertEqual(family_input_context_attribute(family),'gui_lifecycle_inputs')
  bad=types.SimpleNamespace(GUEST_INPUT_CONTEXT='gui_lifecycle_inputs',REQUIRED_FRESH_HARDWARE_GUESTS=False,DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True)
  with self.assertRaisesRegex(ValueError,'dedicated'):family_input_context_attribute(bad)
 def test_context_cannot_name_object_internals(self):
  bad=types.SimpleNamespace(GUEST_INPUT_CONTEXT='__dict__',REQUIRED_FRESH_HARDWARE_GUESTS=True,DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True)
  with self.assertRaisesRegex(ValueError,'attribute'):family_input_context_attribute(bad)
 def test_hardware_disposal_contract_cannot_conflict(self):
  bad=types.SimpleNamespace(DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True,DISPOSE_HARDWARE_GUESTS_AFTER_EXERCISE=False)
  with self.assertRaisesRegex(ValueError,'conflicting'):hardware_family_disposal_required(bad)
 def test_default_success_differences_are_not_ordinary_counts(self):
  r=family.EXPECTED_COUNTS['exercise_compatibility'];self.assertEqual(r,{'cases':0,'function_calls':0,'intentional_differences':2})
  self.assertEqual(sum(v['cases']for v in family.EXPECTED_COUNTS.values()),118)
if __name__=='__main__':unittest.main()
