"""Selection/counting guards only; fake records never count as firmware proof."""
from pathlib import Path
import json,sys,tempfile,types,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from test_runtime_families import exercise_families
from test_system_c import additional_GUI_batches

def fake_module(names,counts,required=(),dependencies=()):
    records=[{'function':name,'label':'unit-counting-only-'+str(i)}for i,name in enumerate(counts)]
    result={'result':'PASS','cases':records,'case_count':len(records),'function_calls':sum(counts.values()),
            'per_function':counts,'intentional_differences':[]}
    return types.SimpleNamespace(FAMILY_FUNCTIONS=names,VOID_CONTRACTS=(),EXTRA_EXERCISES=(),
        REQUIRED_SUBJECT_COVERAGE=required,REQUIRED_C_PROVIDERS=dependencies,
        EXPECTED_COUNTS={'exercise':{'cases':len(records),'function_calls':sum(counts.values())}},
        exercise=lambda *args:result,__doc__='Unit aggregation test only.')

class FamilyRegistryTests(unittest.TestCase):
    def test_partial_new_FS_family_fails_before_loading_any_fixture(self):
        spec={'functions':[{'name':'probe','source':'fs_directory_mutation.c'}]}
        with tempfile.TemporaryDirectory()as folder,patch('test_runtime_families.importlib.import_module')as imported:
            with self.assertRaisesRegex(ValueError,'partially integrated runtime family'):
                exercise_families([],[],Path(folder),spec)
            imported.assert_not_called()
    def test_architectural_CPU_checks_run_before_unrelated_fixture_state(self):
        spec={'functions':[{'name':'cpu_probe','source':'usb_cpu_boundaries.c'},
                           {'name':'integer_probe','source':'runtime_integer.c'}]}
        order=[]
        def load(name):
            order.append(name);subject='cpu_probe'if name=='test_runtime_usb_cpu'else'integer_probe'
            return fake_module((subject,),{subject:1},required=(subject,))
        with tempfile.TemporaryDirectory()as folder,patch('test_runtime_families.importlib.import_module',side_effect=load):
            rows=exercise_families([],[],Path(folder),spec)
        self.assertEqual(order,['test_runtime_usb_cpu','test_runtime_integer'])
        self.assertEqual(list(rows),['CPU_architectural_leaves','runtime_integer'])
    def test_new_family_cannot_pass_with_a_zero_count_subject(self):
        module=fake_module(('one','missing'),{'one':1,'missing':0},required=('one','missing'))
        spec={'functions':[{'name':'one','source':'usb_gpio_status.c'},{'name':'missing','source':'usb_gpio_status.c'}]}
        with tempfile.TemporaryDirectory()as folder,patch('test_runtime_families.importlib.import_module',return_value=module):
            with self.assertRaisesRegex(AssertionError,'lacks direct subject coverage'):
                exercise_families([],[],Path(folder),spec)
            report=json.loads((Path(folder)/'test_runtime_usb_gpio_status/incomplete-subject-coverage-validation.json').read_text(encoding='utf-8'))
            self.assertEqual(report['missing_positive_subjects'],['missing'])
    def test_absolute_GUI_source_names_still_select_complete_family(self):
        module=fake_module(('probe',),{'probe':1},required=('probe',))
        spec={'functions':[{'name':'probe','source':str(Path(tempfile.gettempdir())/'private/gui_packed_rows.c')}]}
        with tempfile.TemporaryDirectory()as folder,patch('test_system_c.importlib.import_module',return_value=module):
            result=additional_GUI_batches([],[],Path(folder),spec)
        self.assertEqual(result['GUI_packed_rows']['case_count'],1)
    def test_GUI_required_dependency_and_positive_coverage_are_enforced(self):
        spec={'functions':[{'name':'one','source':'gui_packed_rows.c'},{'name':'missing','source':'gui_packed_rows.c'}]}
        for module,expected_error,text in [
            (fake_module(('one','missing'),{'one':1},required=('one','missing')),AssertionError,'lacks direct subject coverage'),
            (fake_module(('one','missing'),{'one':1},dependencies=('absent',)),ValueError,'missing GUI family C dependency')]:
            with self.subTest(text=text),tempfile.TemporaryDirectory()as folder,patch('test_system_c.importlib.import_module',return_value=module):
                with self.assertRaisesRegex(expected_error,text):
                    additional_GUI_batches([],[],Path(folder),spec)

if __name__=='__main__':unittest.main()
