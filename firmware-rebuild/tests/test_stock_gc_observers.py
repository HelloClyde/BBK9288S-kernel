"""Host checks for exact observed clone identity and actual retirement guards."""
from pathlib import Path
import struct,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from gui_actual_gc_time_input import GCRemote,CLONE,FREE

class Memory:
    def __init__(self):self.data=bytearray(b'\x6a'*0x10000)
    def read(self,at,size):return bytes(self.data[at:at+size])
    def put(self,at,data):self.data[at:at+len(data)]=data
    def normalize(self,at,data):return data
    def write(self,*args):raise AssertionError('observer wrote guest memory')
    def setregs(self,*args):raise AssertionError('observer changed CPU registers')

def observer():
    r=GCRemote.__new__(GCRemote);r.remote=Memory();r.lookup={'callback':0x9000};r.original={'callback':0x8000}
    r.owned=set();r.external=set();r.positive={};r.watches={};r.owners=[];r.identities=[]
    return r

class ObservedGC(unittest.TestCase):
    def clone(self,corrupt=False):
        r=observer();source=bytearray(168);struct.pack_into('<I',source,64,5);struct.pack_into('<I',source,68,0x4000)
        struct.pack_into('<I',source,88,0x9000)
        expected=bytearray(source);struct.pack_into('<I',expected,64,6);struct.pack_into('<I',expected,68,0)
        if corrupt:expected[120]=1
        r.remote.put(0x2000,expected)
        call={'entry_SP':0x1000,'function':CLONE,'args':[0x3000],'source_bytes':source.hex(),'source_methods':[(88,'callback')]}
        r.watches[0x5000]=[call];v=[0]*21;v[18]=0x1004;v[4]=0x2000
        return r,v
    def test_real_clone_must_match_all168_bytes(self):
        r,v=self.clone();before=r.remote.read(0,0x10000)
        self.assertTrue(r.returned(0x5000,v));self.assertEqual(len(r.owners),1)
        self.assertEqual(r.owners[0]['methods'],[(88,'callback')]);self.assertEqual(before,r.remote.read(0,0x10000))
    def test_non_method_clone_corruption_is_rejected(self):
        r,v=self.clone(corrupt=True)
        with self.assertRaisesRegex(AssertionError,'exact record'):r.returned(0x5000,v)
    def test_retired_normalization_is_exact_field_and_value_only(self):
        r=observer();r.owners=[{'id':0,'GC':0x2000,'methods':[(88,'callback')],'retired':True}]
        r.remote.put(0x2000+88,struct.pack('<I',0x9000));r.remote.put(0x2000+24,struct.pack('<I',0x9000))
        raw=r.remote.read(0x2000,168);out=r.normalize(0x2000,raw)
        self.assertEqual(out[88:92],struct.pack('<I',0x8000));self.assertEqual(out[24:28],raw[24:28])
        self.assertEqual(out[:88],raw[:88]);self.assertEqual(out[92:],raw[92:])
        r.remote.put(0x2000+88,struct.pack('<I',0x7777));raw=r.remote.read(0x2000,168)
        self.assertEqual(r.normalize(0x2000,raw),raw)
    def test_live_method_identity_cannot_be_masked(self):
        r=observer();r.owners=[{'id':0,'GC':0x2000,'methods':[(88,'callback')],'retired':False}]
        with self.assertRaisesRegex(AssertionError,'live cloned method changed'):r.normalize(0x2000,r.remote.read(0x2000,168))
    def test_freegc_requires_both_actual_releases(self):
        for releases,passes in [([0x2000],False),([0x4000,0x2000],True)]:
            r=observer();r.owners=[{'id':0,'GC':0x2000,'pixels':0x4000,'retired':True,'complete':False,'released_storage':releases}]
            call={'entry_SP':0x1000,'function':FREE,'args':[0x2000],'owner':0};r.watches[0x5000]=[call]
            v=[0]*21;v[18]=0x1004
            if passes:self.assertTrue(r.returned(0x5000,v));self.assertTrue(r.owners[0]['complete'])
            else:
                with self.assertRaises(AssertionError):r.returned(0x5000,v)

if __name__=='__main__':unittest.main()
