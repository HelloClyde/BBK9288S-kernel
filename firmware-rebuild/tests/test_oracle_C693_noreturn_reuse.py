"""A unit-only correction cannot authorize changed firmware or test stimuli."""
from pathlib import Path
import sys,tempfile,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import oracle_C693_noreturn_reuse as reuse

class C693NoReturnReuseTests(unittest.TestCase):
    def test_coordinator_can_only_select_the_new_helper(self):
        before='def package():\n'+reuse.OLD_ROUTE+'\n'
        after=before.replace(reuse.OLD_ROUTE,reuse.NEW_ROUTE);reuse.coordinator_route_only(before,after)
        for changed in [after+'\nrun_unchecked_code()\n',after.replace('function_count==693','function_count>0')]:
            with self.assertRaises(ValueError):reuse.coordinator_route_only(before,changed)

    def test_exact_unit_fix_keeps_returning_checks_strict_and_proves_no_return(self):
        before='def check(self):\n'+reuse.OLD_ASSERT+'\n'
        after=before.replace(reuse.OLD_ASSERT,reuse.NEW_ASSERT);reuse.unit_fix_only(before,after)
        for altered in [after.replace('self.assertGreater(', 'self.assertGreaterEqual('),after.replace('0,name','1,name'),
                        after.replace("self.assertFalse(row['returning_ABI_for_nonreturning_paths_claimed'])",'pass'),after+'\npass\n']:
            with self.assertRaises(ValueError):reuse.unit_fix_only(before,altered)

    def test_production_oracle_asset_dependency_changes_and_removed_files_are_rejected(self):
        for name in ['firmware-rebuild/src/usb_task_lifecycle.c','firmware-rebuild/src/a.h',
            'firmware-rebuild/profiles/system-c-recovery-9288s.json','firmware-rebuild/tools/test_system_c.py',
            'firmware-rebuild/tools/test_runtime_fs_streams.py','firmware-rebuild/tests/fixtures/a.c',
            'dependencies.lock.json','firmware-rebuild/tools/config.py']:
            with self.subTest(file=name),self.assertRaises(ValueError):
                reuse.compare_manifests({name:{'sha256':'old'}},{name:{'sha256':'new'}},Path('.'),Path('.'))
            with self.assertRaises(ValueError):reuse.compare_manifests({name:{}},{},Path('.'),Path('.'))

if __name__=='__main__':unittest.main()
