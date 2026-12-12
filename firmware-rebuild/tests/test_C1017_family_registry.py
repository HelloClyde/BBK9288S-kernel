"""Registry/lifecycle host guards; these records are not firmware evidence."""
from contextlib import contextmanager
from pathlib import Path
import sys,tempfile,types,unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from test_runtime_families import exercise_families
from test_system_c import additional_GUI_batches
from runtime_family_guest_scope import hardware_family_disposal_required

ALARM={'alarm_calendar.c','alarm_file_service.c','alarm_select.c'}
FILE_DIALOG={'file_dialog_main.c','file_dialog_paths.c','file_dialog_pointer.c',
             'file_dialog_scan.c','file_dialog_selection.c','file_dialog_windows.c'}
COMBO={'combo_edit_paint.c','combo_edit_registration.c','combobox_messages.c',
       'combobox_proc.c','edit_proc.c','edit_viewport.c'}

def spec_for(sources):
    return {'functions':[{'name':'subject'if i==0 else'other'+str(i),'source':name}
                         for i,name in enumerate(sorted(sources))]}

def module_for(executions,events):
    def execute(name):
        def call(*args):
            events.append(name)
            return {'result':'PASS','case_count':1,'function_calls':1,
                    'per_function':{'subject':1},'cases':[{'function':'subject','label':name}]}
        return call
    return types.SimpleNamespace(FAMILY_FUNCTIONS=('subject',),VOID_CONTRACTS=(),
        REQUIRED_SUBJECT_COVERAGE=('subject',),EXTRA_EXERCISES=tuple(executions[1:]),
        EXPECTED_COUNTS={n:{'cases':1,'function_calls':1}for n in executions},
        **{n:execute(n)for n in executions},__doc__='Host registry contract only.')

class NewFamilyRegistryTests(unittest.TestCase):
    def test_canonical_family_and_legacy_disposal_flags(self):
        for name in ('DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY','DISPOSE_HARDWARE_GUESTS_AFTER_EXERCISE'):
            self.assertTrue(hardware_family_disposal_required(types.SimpleNamespace(**{name:True})))
        self.assertFalse(hardware_family_disposal_required(types.SimpleNamespace()))
        with self.assertRaisesRegex(ValueError,'conflicting'):
            hardware_family_disposal_required(types.SimpleNamespace(
                DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True,DISPOSE_HARDWARE_GUESTS_AFTER_EXERCISE=False))

    def test_alarm_one_fresh_scope_spans_all_four_ordered_exercises(self):
        events=[]
        order=('exercise','exercise_sdk','exercise_natural','exercise_files')
        module=module_for(order,events)
        module.REQUIRED_FRESH_HARDWARE_GUESTS=True
        module.DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True
        @contextmanager
        def family_scope(label,received):
            self.assertEqual(label,'Alarm_service');self.assertIs(received,module)
            events.append('fresh-three-guests')
            try:yield []
            finally:events.append('dispose-three-guests')
        with tempfile.TemporaryDirectory()as folder,patch('test_runtime_families.importlib.import_module',return_value=module):
            result=exercise_families([],[],Path(folder),spec_for(ALARM),family_guest_scope=family_scope)
        self.assertEqual(events,['fresh-three-guests',*order,'dispose-three-guests'])
        self.assertEqual(result['Alarm_service']['case_count'],4)

    def test_alarm_missing_disposal_fails_before_any_exercise(self):
        events=[];module=module_for(('exercise',),events);module.REQUIRED_FRESH_HARDWARE_GUESTS=True
        with tempfile.TemporaryDirectory()as folder,patch('test_runtime_families.importlib.import_module',return_value=module):
            with self.assertRaisesRegex(ValueError,'require disposal'):
                exercise_families([],[],Path(folder),spec_for(ALARM))
        self.assertEqual(events,[])

    def test_partial_new_families_reject_before_import(self):
        for sources,driver in ((ALARM,exercise_families),(FILE_DIALOG,exercise_families),(COMBO,additional_GUI_batches)):
            owner='test_system_c'if driver is additional_GUI_batches else'test_runtime_families'
            with self.subTest(sources=sources),tempfile.TemporaryDirectory()as folder,patch(owner+'.importlib.import_module')as imported:
                with self.assertRaisesRegex(ValueError,'partially integrated'):
                    driver([],[],Path(folder),spec_for({sorted(sources)[0]}))
                imported.assert_not_called()

    def test_combo_required_entry_missing_cannot_pass(self):
        events=[];module=module_for(('exercise',),events)
        module.FAMILY_FUNCTIONS=('subject','other1')
        module.REQUIRED_SUBJECT_COVERAGE=module.FAMILY_FUNCTIONS
        with tempfile.TemporaryDirectory()as folder,patch('test_system_c.importlib.import_module',return_value=module):
            with self.assertRaisesRegex(AssertionError,'lacks direct subject coverage'):
                additional_GUI_batches([],[],Path(folder),spec_for(COMBO))

if __name__=='__main__':unittest.main()
