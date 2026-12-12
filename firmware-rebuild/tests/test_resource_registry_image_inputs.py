"""Exact source-image ROM expectations; never accept either pointer loosely."""
from pathlib import Path
import hashlib,json,struct,sys,tempfile,types,unittest
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from resource_manager_image_inputs import checked_registry_input

class RegistryImageTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.image=Path(self.temp.name)/'kernel.bin';self.slot=0x2000950
        self.provider='native_user_CopyLoginInfo';self.original=0x2065ac0;self.target=0x23b66ba
        self.word=struct.pack('<I',self.target);data=bytearray(64+0x1000)
        data[64+self.slot-0x2000000:68+self.slot-0x2000000]=self.word;self.image.write_bytes(data)
        self.meta={'output_sha256':hashlib.sha256(data).hexdigest(),'symbols':{self.provider:hex(self.target)}}
        self.image.with_suffix('.json').write_text(json.dumps(self.meta),encoding='utf-8')
        self.guest=types.SimpleNamespace(process=types.SimpleNamespace(args=['qemu','-kernel',str(self.image)]))

    def call(self,actual=None):
        return checked_registry_input(self.guest,self.slot,self.provider,self.original,self.target,self.word if actual is None else actual)

    def test_linked_input_requires_its_exact_C_word(self):self.assertEqual(self.call(),self.word)

    def test_factory_pointer_is_rejected_for_a_linked_input(self):
        with self.assertRaisesRegex(AssertionError,'guest ROM slot'):self.call(struct.pack('<I',self.original))

    def test_wrong_metadata_and_wrong_compiled_slot_are_rejected(self):
        self.meta['output_sha256']='0'*64;self.image.with_suffix('.json').write_text(json.dumps(self.meta),encoding='utf-8')
        with self.assertRaisesRegex(AssertionError,'metadata/image mismatch'):self.call()
        data=bytearray(self.image.read_bytes());data[64+self.slot-0x2000000:68+self.slot-0x2000000]=struct.pack('<I',self.original)
        self.image.write_bytes(data);self.meta['output_sha256']=hashlib.sha256(data).hexdigest()
        self.image.with_suffix('.json').write_text(json.dumps(self.meta),encoding='utf-8')
        with self.assertRaisesRegex(AssertionError,'compiled input ROM slot'):self.call()

    def test_original_image_still_requires_factory_word(self):
        from test_c_recovery import config
        self.guest.process.args=['qemu','-kernel',str(config.SOURCE)]
        original=struct.pack('<I',self.original)
        self.assertEqual(self.call(original),original)
        with self.assertRaisesRegex(AssertionError,'guest ROM slot'):self.call(self.word)

if __name__=='__main__':unittest.main()
