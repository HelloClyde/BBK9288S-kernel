"""Reject real captured old variadic ABI without executing or faking formatter."""
from pathlib import Path
import json,struct,sys,tempfile,unittest
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'tools'))
from launcher_formatter_abi_oracle import FormatterGuestAdapter,FormatABIError,FORMAT,FMT,formatter_empty_download_counts
from launcher_home_oracle_common import NEW
class FakeRemote:
 def __init__(self,capture):
  self.capture=capture;self.words=[int(x,16)for x in capture['registers21_raw']];self.stack=bytearray.fromhex(capture['raw_stack_128B_hex']);self.commands=[];self.set_calls=[]
 def command(self,s):self.commands.append(s);return 'T05'if s=='c'else'OK'
 def write(self,a,b):pass
 def setregs(self,v):self.set_calls.append(list(v))
 def regs(self):return self.words[:]
 def read(self,a,n):
  sp=self.capture['entry_SP_raw']
  if sp<=a and a+n<=sp+len(self.stack):return bytes(self.stack[a-sp:a-sp+n])
  return bytes(n)
class FakeGuest:
 def __init__(self,remote):self.remote=remote;self.void_entries=set()
class FormatterABIGuardTests(unittest.TestCase):
 def setUp(self):self.capture=json.loads((P/'fixtures/launcher-formatter-old-onefixed-entry.json').read_text())
 def reject(self,mutate=None):
  remote=FakeRemote(self.capture)
  if mutate:mutate(remote)
  lookup={n:int(v['start'],16)for n,v in NEW.items()}
  with tempfile.TemporaryDirectory()as out:
   adapter=FormatterGuestAdapter(FakeGuest(remote),lookup,Path(out),'factory')
   # The frozen capture targets the original formatter owner. The adapter's
   # public channel must be factory; bad is not an implementation namespace.
   self.assertIsNone(adapter.formatter_contract);self.assertEqual(adapter.format_entry,FORMAT)
   try:
    with self.assertRaises(FormatABIError):adapter.run(lookup['native_home_proc'],[1,2,3,4])
    self.assertNotIn('s',remote.commands,'bad ABI must not execute native formatter entry')
    self.assertEqual(len(remote.set_calls),1,'bad ABI must not fake formatter return by setting PC')
    self.assertEqual(adapter.remote.owned,set(),'all owned breakpoints cleaned after rejection')
    saved=json.loads((Path(out)/'factory-first-ABI-difference.json').read_text());self.assertEqual(saved['result'],'FAIL_REAL_NATIVE_FORMATTER_ABI')
   finally:adapter.close()
 def test_exact40B_precision_input_restored_even_on_exception(self):
  class BytesRemote:
   def __init__(self,data):self.data=data;self.calls=[]
   def read(self,a,n):self.calls.append(('read',a,n));return self.data
   def write(self,a,b):self.calls.append(('write',a,bytes(b)));self.data=bytes(b)
  guests=[FakeGuest(BytesRemote(bytes([i+17])*40))for i in range(3)]
  with self.assertRaisesRegex(RuntimeError,'probe'):
   with formatter_empty_download_counts(guests):
    for g in guests:self.assertEqual(g.remote.data,bytes(40))
    raise RuntimeError('probe')
  for i,g in enumerate(guests):
   self.assertEqual(g.remote.data,bytes([i+17])*40)
   self.assertTrue(all(row[1]==0x22e2ed8 for row in g.remote.calls))
   self.assertEqual(len(g.remote.calls),3)
 def test_actual_onefixed_capture_rejected_before_invalid_write(self):self.reject()
 def test_live_dest_does_not_allow_format_shifted_to_next_slot(self):
  def mutate(r):r.words[6]=r.capture['entry_SP_raw']+44
  self.reject(mutate)
 def test_correct_dest_and_format_still_require_actual_first_vararg(self):
  def mutate(r):
   r.words[6]=r.capture['entry_SP_raw']+44;struct.pack_into('<I',r.stack,4,FMT);struct.pack_into('<I',r.stack,8,1)
  self.reject(mutate)
if __name__=='__main__':unittest.main(verbosity=2)
