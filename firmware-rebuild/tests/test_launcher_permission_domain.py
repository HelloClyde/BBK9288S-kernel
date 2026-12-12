"""Only the eleven explicitly invalid mock return rows may be excluded."""
from pathlib import Path
import gzip,json,sys,unittest
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from launcher_home_oracle_common import original_records
import test_runtime_launcher_home as front

class PermissionDomainTests(unittest.TestCase):
    def setUp(self):
        with gzip.open(ROOT/'firmware-rebuild/tests/fixtures/launcher-home-native-records.json.gz','rt',encoding='utf-8')as stream:
            self.old=json.load(stream)['scan-final']
        self.labels=[f'kind-{kind}-enabled-256'for kind in range(11)]
        self.valid=[r for r in self.old if r['label']not in self.labels]
    def test_all94_valid_records_and_digests_remain_exact(self):
        excluded=original_records('scan-final',self.valid,self.labels)
        self.assertEqual(len(self.valid),94);self.assertEqual([r['label']for r in excluded],self.labels)
        self.assertEqual(front.EXPECTED_COUNTS['exercise']['cases'],1310)
        self.assertIn('native_resource_HasPermission',front.REQUIRED_C_PROVIDERS)
    def test_excluding_any_other_row_or_missing_a_valid_row_fails(self):
        with self.assertRaises(AssertionError):original_records('scan-final',self.valid[:-1],self.labels)
        with self.assertRaises(AssertionError):original_records('scan-final',self.valid,self.labels[:-1]+['kind-0-enabled-255'])
        with self.assertRaises(AssertionError):original_records('basic',self.valid,self.labels)
    def test_valid_record_change_or_reordering_fails(self):
        with self.assertRaises(AssertionError):original_records('scan-final',list(reversed(self.valid)),self.labels)
        changed=[dict(r)for r in self.valid];changed[0]['digest']='changed'
        with self.assertRaises(AssertionError):original_records('scan-final',changed,self.labels)

if __name__=='__main__':unittest.main()
