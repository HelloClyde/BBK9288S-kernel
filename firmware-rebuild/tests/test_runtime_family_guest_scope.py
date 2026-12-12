"""Fresh-instance/code-loading/disposal guards, without running an emulator."""
from pathlib import Path
import hashlib,json,sys,tempfile,types,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from runtime_family_guest_scope import DedicatedFamilyGuests
class GuestScopeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.binary=self.root/'module.bin';self.binary.write_bytes(b'actual test module')
        self.created=[];self.handles=[]
        def constructor(image,folder,label,**options):
            guest=types.SimpleNamespace(image=image,label=label,options=options,writes=[],closed=False)
            guest.remote=types.SimpleNamespace(write=lambda at,data:guest.writes.append((at,data)))
            guest.close=lambda:setattr(guest,'closed',True);self.created.append(guest);return guest
        self.constructor=constructor;self.module=types.SimpleNamespace(REQUIRED_FRESH_HARDWARE_GUESTS=True,DISPOSE_HARDWARE_GUESTS_AFTER_EXERCISE=True)
    def tearDown(self):self.tmp.cleanup()
    def factory(self,constructor=None):
        return DedicatedFamilyGuests(constructor or self.constructor,self.root/'original',self.root/'candidate',{'qemu_args':('fixed-input',)},
          {'functions':[{'name':'void_entry','return':'void'}]},[{'void_entry':1},{'void_entry':2},{'void_entry':3}],
          {'address':'0x23d0000','sha256':hashlib.sha256(self.binary.read_bytes()).hexdigest()},self.binary,self.root/'families')
    def test_fresh_distinct_guests_actual_module_load_and_disposal(self):
        with self.factory()('RTC_driver',self.module)as guests:
            self.assertEqual(len(guests),3);self.assertEqual([g.void_entries for g in guests],[{1},{2},{3}])
            self.assertEqual([g.label for g in guests],['original','linked-C','moved-C'])
            self.assertEqual(guests[0].writes,[]);self.assertEqual(guests[1].writes,[])
            self.assertEqual(guests[2].writes,[(0x23d0000,b'actual test module')])
        self.assertTrue(all(g.closed for g in self.created))
        r=json.loads((self.root/'families/RTC_driver/dedicated-family-lifecycle.json').read_text())
        self.assertEqual(r['result'],'PASS_DISPOSED');self.assertFalse(r['hardware_snapshot_reversibility_claimed'])
    def test_failure_still_disposes_all_and_keeps_primary_exception(self):
        with self.assertRaisesRegex(ValueError,'subject failure'):
            with self.factory()('RTC_driver',self.module):raise ValueError('subject failure')
        self.assertTrue(all(g.closed for g in self.created))
        r=json.loads((self.root/'families/RTC_driver/dedicated-family-lifecycle.json').read_text());self.assertIn('subject failure',r['primary_error'])
    def test_partial_constructor_failure_cleans_created_instances(self):
        def constructor(*args,**kwargs):
            if self.created:raise OSError('second construction failure')
            return self.constructor(*args,**kwargs)
        with self.assertRaisesRegex(OSError,'second construction'):
            with self.factory(constructor)('RTC_driver',self.module):self.fail('must not enter')
        self.assertEqual(len(self.created),1);self.assertTrue(self.created[0].closed)
    def test_missing_disposal_flag_or_nonlocal_label_rejected(self):
        for name,module in [('RTC_driver',types.SimpleNamespace(REQUIRED_FRESH_HARDWARE_GUESTS=True)),('../RTC',self.module)]:
            with self.assertRaises(ValueError):
                with self.factory()(name,module):self.fail('must not enter')
        self.assertEqual(self.created,[])
if __name__=='__main__':unittest.main()
