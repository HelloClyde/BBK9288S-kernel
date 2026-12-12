"""Recovered Frame bodies cannot remain renderer result fixtures."""
from pathlib import Path
from types import SimpleNamespace
import sys,unittest
F=Path(__file__).resolve().parents[1];sys.path.insert(0,str(F/'tools'))
from gui_actual_frame_input import ENTRIES,observe_actual_entries

class ReadOnlyRemote:
 def write(self,*args):raise AssertionError('observer attempted a guest write')
 def setregs(self,*args):raise AssertionError('observer attempted a register/PC write')

class FrameObservers(unittest.TestCase):
 def setup(self):
  lookup={p:0x2396000+16*i for i,(p,_,__)in enumerate(ENTRIES.values())}
  primitives={a:(label,n)for a,(_,label,n)in ENTRIES.items()}
  handlers={a:object()for a in primitives};handlers[0x2020bd0]=object()
  observers={};g=SimpleNamespace();fixture=SimpleNamespace(INSTANT=3,u32=lambda remote,address:7)
  return g,lookup,fixture,primitives,handlers,observers
 def test_real_entries_replace_only_the_explicit_six_models(self):
  g,n,f,p,h,o=self.setup();observe_actual_entries(g,n,f,p,h,o,lambda registers,count:list(range(count)))
  self.assertEqual(set(h),{0x2020bd0});self.assertEqual(set(o),set(n.values()))
 def test_observation_has_no_CPU_or_memory_substitution(self):
  g,n,f,p,h,o=self.setup();observe_actual_entries(g,n,f,p,h,o,lambda registers,count:list(range(count)))
  for address,observer in o.items():
   registers=[0]*21;registers[16]=address;result=observer(ReadOnlyRemote(),registers)
   self.assertIsInstance(result,dict);self.assertNotIn('return',result)
  self.assertEqual(len(g.actual_frame_entries),6)
  self.assertTrue(all(r['return_or_PC_fixture']is False for r in g.actual_frame_entries))
 def test_wrong_entry_identity_is_rejected(self):
  g,n,f,p,h,o=self.setup();observe_actual_entries(g,n,f,p,h,o,lambda registers,count:[])
  with self.assertRaises(AssertionError):next(iter(o.values()))(ReadOnlyRemote(),[0]*21)
 def test_missing_provider_or_changed_old_contract_rejected(self):
  for mutation in('provider','contract'):
   g,n,f,p,h,o=self.setup()
   if mutation=='provider':n.pop('native_gui_Rectangle')
   else:p[0x20209c8]=('Rectangle',6)
   with self.subTest(mutation=mutation),self.assertRaises(ValueError):observe_actual_entries(g,n,f,p,h,o,lambda registers,count:[])

if __name__=='__main__':unittest.main()
