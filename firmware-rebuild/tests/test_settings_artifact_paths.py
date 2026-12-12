"""Real long-parent Windows I/O and byte-exact evidence compression."""
from pathlib import Path
import gzip,sys,tempfile,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from settings_direct_artifacts import write_comparison
class ArtifactPathTests(unittest.TestCase):
    def test_long_parent_has_compact_file_and_exact_comparison_bytes(self):
        with tempfile.TemporaryDirectory(prefix='settings-evidence-')as folder:
            base=Path(folder);out=base/('p'*(212-len(str(base))-1));out.mkdir()
            self.assertEqual(len(str(out)),212)
            old=out/'comparison-values'/'1-native_settings_SetSecondaryEnabled-persist.json.gz'
            self.assertGreater(len(str(old)),260)
            payload=b'{"unaltered":["three", "complete", "raw", "values"]}'
            path=write_comparison(out,1,payload)
            self.assertEqual(path.name,'0001.json.gz');self.assertLess(len(str(path)),260)
            self.assertEqual(gzip.decompress(path.read_bytes()),payload)
    def test_source_function_name_and_clock_do_not_change_compressed_bytes(self):
        with tempfile.TemporaryDirectory()as out:
            a=write_comparison(out,1,b'complete bytes');b=write_comparison(out,22,b'complete bytes')
            self.assertEqual(a.read_bytes(),b.read_bytes())
    def test_invalid_ordinal_rejected_before_path_creation(self):
        with tempfile.TemporaryDirectory()as out:
            for ordinal in (0,-1,10000,'../file'):
                with self.assertRaises(ValueError):write_comparison(out,ordinal,b'')
            self.assertFalse((Path(out)/'comparison-values').exists())
if __name__=='__main__':unittest.main()
