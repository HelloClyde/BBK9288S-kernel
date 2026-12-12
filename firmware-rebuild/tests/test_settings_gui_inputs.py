"""Only one explicit fixture word is changed and its caller value is restored."""
from pathlib import Path
import sys,tempfile,types,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from settings_gui_inputs import unmounted_GUI_input,READY
class Remote:
    def __init__(self,value):self.value=value;self.writes=[]
    def read(self,at,size):assert(at,size)==(READY,4);return self.value
    def write(self,at,data):assert(at,len(data))==(READY,4);self.value=data;self.writes.append((at,data))
class InputLeaseTests(unittest.TestCase):
    def test_three_distinct_caller_words_restored(self):
        remotes=[Remote(value)for value in (b'\0'*4,b'\1\0\0\0',b'\x78\x56\x34\x12')]
        guests=[types.SimpleNamespace(remote=r)for r in remotes]
        with tempfile.TemporaryDirectory()as out:
            with unmounted_GUI_input(guests,out)as ledger:
                self.assertTrue(all(r.value==b'\0'*4 for r in remotes));self.assertEqual(len(ledger),3)
            self.assertEqual([r.value for r in remotes],[b'\0'*4,b'\1\0\0\0',b'\x78\x56\x34\x12'])
            self.assertTrue(all(len(r.writes)==2 for r in remotes))
    def test_exception_restores_before_propagation(self):
        remote=Remote(b'\1\0\0\0');guest=types.SimpleNamespace(remote=remote)
        with tempfile.TemporaryDirectory()as out:
            with self.assertRaisesRegex(RuntimeError,'scenario failure'):
                with unmounted_GUI_input([guest],out):raise RuntimeError('scenario failure')
        self.assertEqual(remote.value,b'\1\0\0\0')
    def test_no_filesystem_provider_or_transport_interposition(self):
        remote=Remote(b'\1\0\0\0');guest=types.SimpleNamespace(remote=remote)
        with tempfile.TemporaryDirectory()as out:
            with unmounted_GUI_input([guest],out):
                self.assertEqual(set(vars(guest)),{'remote'})
                self.assertEqual(set(vars(remote)),{'value','writes'})
        self.assertTrue(all(at==READY and len(data)==4 for at,data in remote.writes))
if __name__=='__main__':unittest.main()
