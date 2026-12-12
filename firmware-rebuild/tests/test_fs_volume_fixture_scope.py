"""Host-only negative tests for explicit device fixture ownership/unwind."""
from pathlib import Path
import sys,types,unittest
from unittest.mock import patch
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools')]
from test_c_recovery import config
from fs_volume_oracle import VolumeGuestAdapter,PROBE_STATE,PROBE_STATE_SIZE
import test_runtime_fs_volume as portable
from contextlib import contextmanager

class Remote:
 def __init__(self,fail_at=None):self.data={};self.active=set();self.fail_at=fail_at
 def read(self,a,n):return bytes(self.data.get(a+i,0x5a)for i in range(n))
 def write(self,a,raw):self.data.update({a+i:v for i,v in enumerate(raw)})
 def command(self,text):
  if text.startswith(('Z0,','z0,')):
   at=int(text.split(',')[1],16)
   if text.startswith('Z0,'):
    if at==self.fail_at:return 'E01'
    self.active.add(at)
   else:self.active.discard(at)
   return 'OK'
  raise AssertionError('host-only scope test cannot execute a guest')
class Guest:
 def __init__(self):
  self.remote=Remote();self.void_entries={0x1234};self.process=types.SimpleNamespace(args=list(portable.REQUIRED_GUEST_QEMU_ARGS))

@contextmanager
def no_RTC(*args):yield []

class VolumeFixtureScopeTests(unittest.TestCase):
 probe={'volume_probe_init':0x27c0000,'volume_probe_format':0x27c0012,'volume_probe_progress':0x27c0046}
 def test_device_BP_partial_installation_unwinds(self):
  guest=Guest();guest.remote.fail_at=self.probe['volume_probe_progress']
  with self.assertRaises(AssertionError):VolumeGuestAdapter(guest,{0x207d56e},self.probe)
  self.assertEqual(guest.remote.active,set())
 def records(self):
  names=portable.REQUIRED_C_PROVIDERS
  old={n:0x2050000+i*16 for i,n in enumerate(names)}
  return [old,{n:0x2396000+i*16 for i,n in enumerate(names)},{n:0x2700000+i*16 for i,n in enumerate(names)}]
 def state(self,guests):return[(g.remote.read(0x27c0000,168),g.remote.read(PROBE_STATE,PROBE_STATE_SIZE),g.remote.read(0x27ff020,2),set(g.remote.active),id(g.void_entries),set(g.void_entries))for g in guests]
 def probe_result(self):return(bytes([0xa5])*168,self.probe,{'test_only':True})
 def test_newly_recovered_block_provider_fixture_rejected_and_RAM_restored(self):
  guests=[Guest()for _ in range(3)];lookup=self.records();lookup[0]['native_fs_block_read']=0x2081e62;lookup[1]['native_fs_block_read']=0x239f000
  before=self.state(guests)
  import tempfile
  with tempfile.TemporaryDirectory(prefix='bbk-volume-scope-')as out:
   with patch.object(portable,'build_probe',return_value=self.probe_result()):
    with self.assertRaisesRegex(AssertionError,'obsolete backend fixture'):portable.exercise(guests,lookup,out)
  self.assertEqual(before,self.state(guests))
 def test_error_in_case_body_unwinds_all_adapters_code_state_and_RET(self):
  import tempfile
  guests=[Guest()for _ in range(3)];lookup=self.records();before=self.state(guests)
  with tempfile.TemporaryDirectory(prefix='bbk-volume-scope-')as out:
   with patch.object(portable,'build_probe',return_value=self.probe_result()),patch.object(portable,'actual_RTC_bridges',no_RTC),patch.object(portable,'_exercise',side_effect=RuntimeError('forced case failure')):
    with self.assertRaisesRegex(RuntimeError,'forced case failure'):portable.exercise(guests,lookup,out)
  self.assertEqual(before,self.state(guests))
if __name__=='__main__':unittest.main()
