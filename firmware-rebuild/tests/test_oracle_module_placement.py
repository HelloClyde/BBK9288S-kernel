"""Real-size boundaries, app exclusion and fail-closed moved-image checks."""
from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from oracle_module_placement import START,LIMIT,choose_moved_module_address,validate_moved_module_extents

class PlacementTests(unittest.TestCase):
    def test_C1017_keeps_existing_proven_address(self):
        p={'address':hex(START),'bytes':193268}
        self.assertEqual(choose_moved_module_address(p,needs_application_range=True),0x23d0000)
        r=validate_moved_module_extents(p,{'address':'0x23d0000','bytes':193268})
        self.assertEqual(r['bytes_before_heap'],3340)
    def test_growing_module_uses_gap_without_lowering_heap_boundary(self):
        p={'address':hex(START),'bytes':198000}
        q=choose_moved_module_address(p,needs_application_range=True)
        self.assertEqual(q,0x23c7000)
        r=validate_moved_module_extents(p,{'address':hex(q),'bytes':198000})
        self.assertGreaterEqual(int(r['moved_start'],16),int(r['primary_end'],16))
        self.assertLess(int(r['moved_end'],16),LIMIT)
        self.assertLess(int(r['moved_end'],16),0x2700000)
    def test_unfit_two_copy_budget_and_invalid_primary_fail(self):
        for p in ({'address':hex(START),'bytes':220000},{'address':hex(START),'bytes':0},
                  {'address':hex(START),'bytes':True},{'address':hex(START+4),'bytes':193268}):
            with self.subTest(primary=p),self.assertRaises(ValueError):
                choose_moved_module_address(p,needs_application_range=True)
    def test_actual_moved_size_is_checked_after_linking(self):
        p={'address':hex(START),'bytes':198000}
        for q in ({'address':'0x23c6000','bytes':198000},
                  {'address':'0x23c7000','bytes':LIMIT-0x23c7000},
                  {'address':'0x23c7002','bytes':198000}):
            with self.subTest(moved=q),self.assertRaises(ValueError):validate_moved_module_extents(p,q)
    def test_without_application_fixture_retains_established_separate_region(self):
        self.assertEqual(choose_moved_module_address({'address':hex(START),'bytes':141636},needs_application_range=False),0x2700000)
if __name__=='__main__':unittest.main()
