"""Direct subject metadata and stale/missing provider guards; no QEMU launch."""
from pathlib import Path
import collections,os,sys,unittest
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;TOOLS=HERE.parent/'tools'
REPO=next(root for root in HERE.parents if(root/'firmware-rebuild/tools/rsp_transport.py').is_file())
sys.path[:0]=[str(TOOLS),os.environ.get('BBK_SETTINGS_FIXTURE_TOOLS',str(TOOLS)),str(REPO/'firmware-rebuild/tools')]
import test_runtime_system_settings as family
import settings_direct_scenarios as direct
class Tests(unittest.TestCase):
    def lookups(self):return [{name:base+4*j for j,name in enumerate(direct.DIRECT_FUNCTIONS)}for base in (0x2060000,0x2396000,0x2700000)]
    def test_exact_missing19_and_one_subject_per_recipe(self):
        self.assertEqual(len(direct.DIRECT_FUNCTIONS),19);self.assertEqual(len(set(direct.DIRECT_FUNCTIONS)),19)
        counts=collections.Counter(n for n,variant in direct.RECIPES)
        self.assertEqual(len(direct.RECIPES),22);self.assertEqual(set(counts),set(direct.DIRECT_FUNCTIONS))
        self.assertEqual({n for n,c in counts.items()if c==2},{'native_settings_DrawOptionBitmap','native_settings_SetPrimaryEnabled','native_settings_SetSecondaryEnabled'})
    def test_all80_are_required_subjects(self):
        self.assertEqual(family.REQUIRED_SUBJECT_COVERAGE,family.FAMILY_FUNCTIONS)
        self.assertEqual(len(family.REQUIRED_SUBJECT_COVERAGE),80)
        self.assertTrue(set(direct.DIRECT_FUNCTIONS)<=set(family.FAMILY_FUNCTIONS))
        self.assertEqual(family.EXPECTED_COUNTS['exercise_direct_entries'],{'cases':22,'function_calls':22})
        self.assertEqual(family.EXTRA_EXERCISES[-1],'exercise_direct_entries')
    def test_actual_distinct_C_provider_maps_accepted(self):direct.validate_lookup(self.lookups())
    def test_missing_subject_rejected(self):
        lookup=self.lookups();lookup[2].pop(direct.DIRECT_FUNCTIONS[0])
        with self.assertRaisesRegex(ValueError,'direct subject missing'):direct.validate_lookup(lookup)
    def test_factory_alias_is_not_direct_C_coverage(self):
        lookup=self.lookups();name=direct.DIRECT_FUNCTIONS[-1];lookup[1][name]=lookup[0][name]
        with self.assertRaisesRegex(ValueError,'remains factory body'):direct.validate_lookup(lookup)
if __name__=='__main__':unittest.main(verbosity=2)
