"""Guard explicit model selection and the native image's compatibility boundary."""
import copy,json,struct,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import build_sd_candidate as sd
import config
import patch_firmware as fw

class ModelTests(unittest.TestCase):
    def test_native_keeps_exact_original_without_600_inputs(self):
        with tempfile.TemporaryDirectory(prefix='9288s-profile-') as temp:
            out=Path(temp)
            sd.build(config.SOURCE,Path('missing-donor'),Path('missing-tools'),out,'9288s-reference')
            image=out/(sd.NATIVE_NAME+'.bin')
            self.assertEqual(image.read_bytes(),config.SOURCE.read_bytes())
            meta=json.loads(image.with_suffix('.json').read_text())
            self.assertEqual((meta['target'],meta['backlight_levels'],meta['usb_luns']),('9288s',2,1))

    def test_native_refuses_overwrite_and_unknown_source(self):
        p=Path('somewhere')/(sd.NATIVE_NAME+'.bin')
        with self.assertRaisesRegex(ValueError,'overwrite an input'):
            sd.build(p,Path('missing'),Path('missing'),p.parent,'9288s-reference')
        with tempfile.TemporaryDirectory(prefix='9288s-wrong-input-') as temp:
            out=Path(temp);wrong=out/'wrong.bin';data=bytearray(config.SOURCE.read_bytes())
            data[-1]^=1;struct.pack_into('<Q',data,24,fw.checksum(data[64:]));wrong.write_bytes(data)
            with self.assertRaisesRegex(ValueError,'wrong 9288S source'):
                sd.build(wrong,Path('missing'),Path('missing'),out,'9288s-reference')
            self.assertFalse((out/(sd.NATIVE_NAME+'.bin')).exists())

    def test_unknown_target_fails_before_io(self):
        with self.assertRaisesRegex(ValueError,'target must be'):
            sd.build(Path('missing'),Path('missing'),Path('missing'),Path('missing'),'unsupported')

    def test_loader_signature_refuses_unsafe_memory_ranges(self):
        spec=json.loads((ROOT/'research/TSW600_LOADER_SIGNATURE.json').read_text())
        sd.validate_signature(spec)
        for value in ('0x300f46','0x26070d5','0x2800000'):
            bad=copy.deepcopy(spec);bad['vector_words'][0]=value
            with self.assertRaises(ValueError):sd.validate_signature(bad)
        bad=copy.deepcopy(spec);bad['code_windows'][0]['address']='0x300f46'
        with self.assertRaises(ValueError):sd.validate_signature(bad)

if __name__=='__main__':unittest.main()
