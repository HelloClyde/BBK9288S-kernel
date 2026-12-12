"""Focused type and provider-preflight rejection tests; no QEMU or native calls."""
import os,subprocess,tempfile,unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from test_c_recovery import config
import test_runtime_format as M
class FormatHostContracts(unittest.TestCase):
 def incompatible(self,declaration):
  original=(Path(__file__).parent/'fixtures/format_caller_probe.c').read_text()
  with tempfile.TemporaryDirectory(prefix='bbk-format-type-negative-')as folder:
   source=Path(folder)/'wrong.c';source.write_text(original+'\n'+declaration+'\n')
   run=subprocess.run([str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Werror','-fsyntax-only',str(source)],capture_output=True,text=True)
   self.assertNotEqual(run.returncode,0);self.assertIn('incompatible function pointer types',run.stderr)
 def test_word_addresses_cannot_bind_typed_character_provider(self):
  self.incompatible('int (*wrong)(unsigned,unsigned,...)=native_runtime_sprintf;')
 def test_one_fixed_parameter_cannot_bind_two_fixed_provider(self):
  self.incompatible('int (*wrong)(char *,...)=native_runtime_sprintf;')
 def test_mutable_format_pointer_is_a_different_contract(self):
  self.incompatible('int (*wrong)(char *,char *,...)=native_runtime_sprintf;')
 def test_nonvariadic_pointer_is_a_different_contract(self):
  self.incompatible('int (*wrong)(char *,const char *)=native_runtime_sprintf;')
 def test_missing_real_provider_rejected_before_guest_access(self):
  with self.assertRaisesRegex(AssertionError,'missing actual C provider'):
   with M.lease([object()]*3,[{}]*3):self.fail('missing provider accepted')
 def test_word_adapter_requires_actual_helper_symbol(self):
  with self.assertRaisesRegex(AssertionError,'ordinary word-adapter ELF symbol'):
   M.exercise_callers([object()]*3,[{}]*3,Path('.'))
if __name__=='__main__':unittest.main()
