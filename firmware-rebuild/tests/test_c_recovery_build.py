"""Guard the direct C substitution experiment and its observable equivalence."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
import source_tree
from rebuild_subsystems import build
from link_c_module import build as link_probe
import config

class DirectCRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out=ROOT/'firmware-rebuild/build/c-recovery'
        if not(cls.out/'subsystems-validation.json').exists():raise unittest.SkipTest('build C recovery experiment first')
        cls.report=json.loads((cls.out/'subsystems-validation.json').read_text(encoding='utf-8'))
        cls.source=config.SOURCE.read_bytes();cls.binary=(cls.out/'kernel-9288s-subsystems-rebuilt.bin').read_bytes()
        cls.spec=json.loads((ROOT/'firmware-rebuild/profiles/c-recovery-9288s.json').read_text())

    def test_only_declared_native_slots_and_checksum_change(self):
        self.assertEqual(len(self.source),len(self.binary));self.assertEqual(self.source[:24],self.binary[:24])
        self.assertEqual(self.source[32:64],self.binary[32:64])
        ranges=[(int(f['start'],16)-0x2000000+64,int(f['end'],16)-0x2000000+64)for f in self.spec['functions']]
        differences=[i for i in range(64,len(self.binary))if self.binary[i]!=self.source[i]]
        self.assertTrue(differences)
        self.assertTrue(all(any(a<=i<b for a,b in ranges)for i in differences))
        self.assertEqual(len(differences),self.report['changed_body_bytes'])
        self.assertEqual(self.report['new_hooks'],0);self.assertEqual(self.report['new_extension_bytes'],0)

    def test_actual_C_sections_occupy_original_entries_without_trampolines(self):
        sections=subprocess.run([str(config.TOOLCHAIN/'llvm-readelf.exe'),'-SW',str(self.out/'subsystems.elf')],
            capture_output=True,text=True,check=True).stdout
        found=json.loads((self.out/'kernel-9288s-subsystems-rebuilt.json').read_text())['symbols']
        for item in self.spec['functions']:
            name=item['name'];address=int(item['start'],16);capacity=int(item['end'],16)-address
            self.assertEqual(int(found[name],16),address)
            match=re.search(r'\.c_'+name+r'\s+PROGBITS\s+([0-9a-f]+)\s+[0-9a-f]+\s+([0-9a-f]+)',sections)
            self.assertIsNotNone(match,name);self.assertEqual(int(match[1],16),address)
            self.assertLessEqual(int(match[2],16),capacity)
            self.assertGreater(int(match[2],16),0)
        self.assertEqual(len(self.report['C_functions_compiled']),4)

    def test_sources_are_current_and_legacy_API_records_remain_identical(self):
        for name,expected in self.report['C_sources_sha256'].items():
            self.assertEqual(hashlib.sha256((source_tree.sources(ROOT/'firmware-rebuild/src').file(name)).read_bytes()).hexdigest(),expected)
        for address,size in [(0x20002ac,0xb60-0x2ac),(0x21e75e0,19*344)]:
            at=address-0x2000000+64;self.assertEqual(self.binary[at:at+size],self.source[at:at+size])
        self.assertFalse(self.report['byte_identical'])

    def test_experiments_cannot_overwrite_baseline_or_use_unsafe_scratch(self):
        with self.assertRaisesRegex(ValueError,'separate output'):
            build(ROOT/'firmware-rebuild/build/subsystems',ROOT/'firmware-rebuild/profiles/c-recovery-9288s.json')
        with self.assertRaisesRegex(ValueError,'scratch window'):link_probe(self.out,0x2400000)

    def test_original_in_place_C_and_moved_C_agree_on_all_differential_cases(self):
        path=ROOT/'firmware-rebuild/build/c-differential/C-differential-validation.json'
        if not path.exists():self.skipTest('run test_c_recovery.py first')
        result=json.loads(path.read_text())
        self.assertEqual(result['C_kernel_sha256'],hashlib.sha256(self.binary).hexdigest())
        self.assertEqual(result['cases'],4033);self.assertEqual(len(result['per_function']),4)
        self.assertTrue(result['relocated_C_functions_equal'])
        self.assertTrue(result['defined_returns_equal']);self.assertTrue(result['observable_memory_equal'])
        self.assertTrue(result['callee_saved_registers_and_SP_preserved'])

if __name__=='__main__':unittest.main()
