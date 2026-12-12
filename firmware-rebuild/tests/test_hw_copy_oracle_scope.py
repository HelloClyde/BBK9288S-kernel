"""Host-only cleanup and explicit negative-breakpoint ownership tests."""
import tempfile,unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from types import SimpleNamespace
import test_gui_hw_copy as family
NAME=family.FAMILY_FUNCTIONS[0]
class Remote:
 def __init__(self,old=False):self.mem={};self.registers=list(range(21));self.bp={family.STOP,0x7770}|({0x2005332}if old else set())
 def read(self,a,n):return bytes(self.mem.get(a+i,0)for i in range(n))
 def write(self,a,b):self.mem.update((a+i,v)for i,v in enumerate(b))
 def regs(self):return list(self.registers)
 def setregs(self,v):self.registers=list(v)
 def command(self,s):
  if s=='c':self.write(family.ARENA+8,b'changed');self.registers=[99]*21;raise RuntimeError('controlled host failure')
  kind,at,_=s.split(',');at=int(at,16)
  if kind=='Z0':self.bp.add(at)
  elif kind=='z0':self.bp.remove(at)
  else:raise AssertionError(s)
  return 'OK'
class HWCopyScopeTests(unittest.TestCase):
 def fixtures(self,prior=False):
  gs=[SimpleNamespace(remote=Remote(prior and i>0))for i in range(3)]
  if prior:
   for g in gs:g.hw_copy_inputs={'existing_breakpoints':frozenset(g.remote.bp)}
  return gs,[{NAME:0x2005332},{NAME:0x2396000},{NAME:0x23c8000}]
 def check_failure_restore(self,prior):
  gs,look=self.fixtures(prior);before=[(g.remote.regs(),set(g.remote.bp))for g in gs]
  with tempfile.TemporaryDirectory()as out:
   with self.assertRaisesRegex(RuntimeError,'controlled host failure'):family.exercise(gs,look,out)
  for g,(regs,bp)in zip(gs,before):
   self.assertEqual(g.remote.regs(),regs);self.assertEqual(g.remote.bp,bp);self.assertEqual(g.remote.read(family.ARENA+8,7),bytes(7))
 def test_exception_restores_caller_scope(self):self.check_failure_restore(False)
 def test_declared_existing_negative_guard_is_preserved(self):self.check_failure_restore(True)
 def test_old_native_lookup_is_rejected(self):
  gs,look=self.fixtures();look[1][NAME]=look[0][NAME]
  with tempfile.TemporaryDirectory()as out:
   with self.assertRaisesRegex(AssertionError,'not linked'):family.exercise(gs,look,out)
  self.assertTrue(all(g.remote.bp=={family.STOP,0x7770}for g in gs))
if __name__=='__main__':unittest.main()
