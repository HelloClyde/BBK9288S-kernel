"""Keep corrected-domain invocations out of ordinary equality totals."""
from pathlib import Path
import copy,gzip,json,sys,tempfile,types,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
import test_gui_basic_controls as controls
from test_system_c import additional_GUI_batches,require_complete_coverage
from test_runtime_families import record_envelope,exercise_families

class OracleObservationCounts(unittest.TestCase):
    def test_incomplete_coverage_keeps_raw_records_and_never_emits_a_pass(self):
        rows=[{'function':'present','label':'actual-case','digest':'unchanged'}];saved=copy.deepcopy(rows)
        spec={'functions':[{'name':'present'},{'name':'missing'}]}
        with tempfile.TemporaryDirectory()as folder:
            out=Path(folder)
            with self.assertRaisesRegex(AssertionError,'missing'):
                require_complete_coverage({'present':2,'missing':0,'unexpected':1},rows,spec,{'kernel':'bound-image'},out)
            proof=json.loads((out/'incomplete-subject-coverage-validation.json').read_text(encoding='utf-8'))
            self.assertFalse(proof['full_validation_passed']);self.assertEqual(proof['missing_positive_subjects'],['missing'])
            self.assertEqual(proof['unexpected_subjects'],['unexpected']);self.assertEqual(proof['counted_subject_calls'],3)
            with gzip.open(out/'incomplete-subject-coverage-cases.json.gz','rt',encoding='utf-8')as stream:self.assertEqual(json.load(stream),saved)
            self.assertFalse((out/'system-C-differential-validation.json').exists())
        self.assertEqual(rows,saved)

    def test_family_can_fail_at_its_boundary_before_the_rest_of_the_full_oracle(self):
        spec={'functions':[{'name':name,'source':source,'return':'int'}for name,source in
            [('a','fs_paths.c'),('b','fs_paths_init.c'),('c','runtime_memset.c')]]}
        result={'case_count':2,'function_calls':2,'per_function':{'a':1,'b':1,'c':0},
            'cases':[{'function':name,'label':name}for name in ('a','b')]}
        module=types.SimpleNamespace(FAMILY_FUNCTIONS=('a','b','c'),REQUIRED_SUBJECT_COVERAGE=('a','b','c'),
            VOID_CONTRACTS=(),EXTRA_EXERCISES=(),EXPECTED_COUNTS={'exercise':{'cases':2,'function_calls':2}},exercise=lambda *args:result)
        with tempfile.TemporaryDirectory()as folder,patch('test_runtime_families.importlib.import_module',return_value=module):
            with self.assertRaisesRegex(AssertionError,"lacks direct subject coverage.*c"):
                exercise_families([None]*3,[{}]*3,Path(folder),spec)
            proof=json.loads((Path(folder)/'test_runtime_fs_paths/incomplete-subject-coverage-validation.json').read_text(encoding='utf-8'))
            self.assertEqual(proof['missing_positive_subjects'],['c']);self.assertFalse(proof['full_validation_passed'])

    def test_runtime_record_metadata_preserves_raw_context_and_existing_labels(self):
        row={'function':'native_usb_task','mode':'suspend','initial_timeout':3,'digest':'unchanged'}
        original=copy.deepcopy(row);wrapped=record_envelope(row,'USB_task','exercise_task_context',2)
        self.assertEqual(row,original)
        self.assertEqual({k:wrapped[k]for k in original},original)
        self.assertEqual(wrapped['label'],'USB_task:exercise_task_context:2')
        self.assertEqual(record_envelope({**row,'label':'actual-case'},'USB_task','exercise',0)['label'],'actual-case')
        with self.assertRaises(ValueError):record_envelope({'digest':'no subject'},'family','exercise',0)

    def test_registration_keeps_ten_actual_calls_but_only_four_equal_calls(self):
        ordinary=[{'function':'native_gui_'+widget+'_register'}for widget in ['button','static']for _ in range(2)]
        observed=[{'widget':widget}for widget in ['button','static']for _ in range(3)]
        raw={'cases':ordinary,'intentional_differences':observed,'per_function':{
            'native_gui_button_register':5,'native_gui_static_register':5},'function_calls':10}
        with patch.object(controls,'_registration',return_value=copy.deepcopy(raw)):
            result=controls.exercise_registration_correction(None,None,None)
        self.assertEqual(result['function_calls'],4)
        self.assertEqual(result['actual_function_calls_including_domain_observations'],10)
        self.assertEqual(len(result['intentional_differences']),6)
        self.assertEqual(result['cases'],ordinary)

    def test_domain_observations_remain_separate_from_sequence_and_call_counts(self):
        name='native_gui_caption_alloc';observed=[{'label':'poison0','different':False},{'label':'poison55','different':True}]
        result={'cases':[{'function':name,'label':'two-call sequence'}],'case_count':1,
            'function_calls':2,'per_function':{name:2},'input_domain_corrections':observed,'input_domain_observation_count':2}
        module=types.SimpleNamespace(FAMILY_FUNCTIONS=(name,),VOID_CONTRACTS=(),EXTRA_EXERCISES=(),
            EXPECTED_COUNTS={'exercise':{'cases':1,'function_calls':2,'input_domain_observations':2}},exercise=lambda *args:result)
        spec={'functions':[{'name':name,'source':'gui_caption_pool.c','return':'unsigned'}]}
        with tempfile.TemporaryDirectory()as directory,patch('test_system_c.importlib.import_module',return_value=module):
            group=additional_GUI_batches([None]*3,[{}]*3,Path(directory),spec)['GUI_captions']
        self.assertEqual((group['case_count'],group['function_calls']),(1,2))
        self.assertEqual(group['input_domain_observations'],observed)
        self.assertEqual(group['intentional_differences'],[])

if __name__=='__main__':unittest.main()
