"""Guard precise control migration, private compiler ABI and class producer."""
import copy,json,sys,unittest
from pathlib import Path
F=Path(__file__).resolve().parents[1];sys.path.insert(0,str(F/'tools'))
from run_progressbar_actual import progress_contract
class ProgressCatalog(unittest.TestCase):
 def setUp(self):self.spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text(encoding='utf8'))
 def test_complete_closure(self):
  rows=progress_contract(self.spec);self.assertEqual(len(rows),4);self.assertEqual(sum(int(r[2],0)-int(r[1],0)for r in rows),1382)
 def test_old_numeric_class_import_rejected(self):
  self.spec['imports']['native_gui_lifecycle_ProgressBarProc']='0x2015e62'
  with self.assertRaisesRegex(ValueError,'bypasses recovered'):progress_contract(self.spec)
 def test_retired_class_alias_rejected(self):
  self.spec['bindings']['native_gui_lifecycle_ProgressBarProc']='native_gui_progressbar_proc'
  with self.assertRaisesRegex(ValueError,'actual C WindowProc'):progress_contract(self.spec)
 def test_wrong_class_owner_rejected(self):
  self.spec['bindings']['native_gui_lifecycle_ProgressBarProc']='native_gui_button_proc'
  with self.assertRaisesRegex(ValueError,'actual C WindowProc'):progress_contract(self.spec)
 def test_one_word_private_pair_return_rejected(self):
  next(f for f in self.spec['functions']if f['name']=='native_runtime_QuotRemPair')['return']='int'
  with self.assertRaisesRegex(ValueError,'closure/ABI'):progress_contract(self.spec)
 def test_missing_paint_closure_rejected(self):
  self.spec['functions']=[f for f in self.spec['functions']if f['name']!='native_gui_progressbar_Paint']
  with self.assertRaisesRegex(ValueError,'closure/ABI'):progress_contract(self.spec)
 def test_guessed_windowproc_range_rejected(self):
  next(f for f in self.spec['functions']if f['name']=='native_gui_progressbar_proc')['end']='0x2016066'
  with self.assertRaisesRegex(ValueError,'closure/ABI'):progress_contract(self.spec)
if __name__=='__main__':unittest.main()
