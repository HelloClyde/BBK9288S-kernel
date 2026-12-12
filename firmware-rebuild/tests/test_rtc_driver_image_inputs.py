"""Exact-slot/header/metadata counterexamples; no QEMU or firmware changes."""
import hashlib,json,struct,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from rtc_driver_image_inputs import checked_SDK_slot
class RtcSDKInputTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='time-SDK-slot-unit-');self.path=Path(self.temp.name)/'kernel.bin'
        self.slot=0x200089c;self.provider='native_rtc_SetCurrDateTime';self.target=0x23b0000
        self.bytes=bytearray(0xb00);self.bytes[64+self.slot-0x2000000:68+self.slot-0x2000000]=struct.pack('<I',self.target)
        self.path.write_bytes(self.bytes);self.meta={'output_sha256':hashlib.sha256(self.bytes).hexdigest(),'symbols':{self.provider:hex(self.target)}}
        self.path.with_suffix('.json').write_text(json.dumps(self.meta));self.guest=SimpleNamespace(process=SimpleNamespace(args=['qemu','-kernel',str(self.path)]))
    def tearDown(self):self.temp.cleanup()
    def test_exact_integrated_slot(self):
        row=checked_SDK_slot(self.guest,self.slot,self.provider,self.target,struct.pack('<I',self.target));self.assertEqual(row['execution_target'],hex(self.target))
    def test_wrong_slot_or_provider(self):
        for slot,name in [(self.slot+4,self.provider),(self.slot,'native_rtc_GetCurrDateTime')]:
            with self.assertRaises(AssertionError):checked_SDK_slot(self.guest,slot,name,self.target,struct.pack('<I',self.target))
    def test_wrong_address_not_identity_mapped(self):
        for target,actual in [(self.target+2,struct.pack('<I',self.target)),(self.target,struct.pack('<I',0x2004ec0))]:
            with self.assertRaises(AssertionError):checked_SDK_slot(self.guest,self.slot,self.provider,target,actual)
    def test_metadata_and_input_word_strict(self):
        self.meta['output_sha256']='0'*64;self.path.with_suffix('.json').write_text(json.dumps(self.meta))
        with self.assertRaises(AssertionError):checked_SDK_slot(self.guest,self.slot,self.provider,self.target,struct.pack('<I',self.target))
        self.meta['output_sha256']=hashlib.sha256(self.bytes).hexdigest();self.meta['symbols'][self.provider]=hex(self.target+4);self.path.with_suffix('.json').write_text(json.dumps(self.meta))
        with self.assertRaises(AssertionError):checked_SDK_slot(self.guest,self.slot,self.provider,self.target+4,struct.pack('<I',self.target+4))
if __name__=='__main__':unittest.main()
