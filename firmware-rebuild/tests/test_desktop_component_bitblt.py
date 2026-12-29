from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from desktop_component_bitblt import *
class DesktopBitBltBoundaryTests(unittest.TestCase):
 def test_factory_and_two_actual_placements(self):
  for i,target in enumerate((FACTORY_BITBLT,0x2397000,0x23d1000)):
   self.assertEqual(component_BitBlt_endpoint({PROVIDER:target},i),target)
   self.assertEqual(component_BitBlt_endpoint({PROVIDER:target,ALIAS:target},i),target)
 def test_stale_actual_provider_and_alias_are_rejected(self):
  for row in ({PROVIDER:FACTORY_BITBLT},{PROVIDER:0x2397000,ALIAS:FACTORY_BITBLT},{ALIAS:0x2397000}):
   with self.assertRaises(ValueError):component_BitBlt_endpoint(row,1)
 def test_invalid_factory_or_address_is_rejected(self):
  for i,target in ((0,0x2397000),(1,0),(1,0x2400000),(1,'0x2397000')):
   with self.assertRaises(ValueError):component_BitBlt_endpoint({PROVIDER:target},i)
 def test_unrecovered_legacy_profile_uses_original_declared_receiver(self):
  self.assertEqual(component_BitBlt_endpoint({},1),FACTORY_BITBLT)
if __name__=='__main__':unittest.main()
