from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from basic_renderer_components import *
class BasicRendererBoundaryTests(unittest.TestCase):
 def test_exact_factory_and_C_placements(self):
  for factory,(name,aliases)in CONTRACTS.items():
   for i,target in enumerate((factory,0x23b0000,0x23e0000)):
    row={name:target,**{a:target for a in aliases}}
    self.assertEqual(renderer_component_endpoint({name:target},i,factory),target)
    self.assertEqual(renderer_component_endpoint(row,i,factory),target)
 def test_stale_provider_or_alias_is_rejected(self):
  factory=0x2027574;name,aliases=CONTRACTS[factory]
  for row in ({name:factory},{name:0x23b0000,aliases[0]:factory},{aliases[0]:0x23b0000}):
   with self.assertRaises(ValueError):renderer_component_endpoint(row,1,factory)
 def test_unknown_boundaries_are_never_rebound(self):
  with self.assertRaises(ValueError):renderer_component_endpoint({},1,0x202773a)
 def test_legacy_unrecovered_profile_keeps_declared_native_fixture(self):
  self.assertEqual(renderer_component_endpoint({},1,0x201d29a),0x201d29a)
if __name__=='__main__':unittest.main()
