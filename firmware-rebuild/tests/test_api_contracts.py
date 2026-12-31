"""Actual generated API types must agree with providers, including aliases."""
from pathlib import Path
import json,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from legacy_sources import flat_sources
from test_native_api_registry import run

class APIContractTests(unittest.TestCase):
    def test_generated_actual_types_and_incompatible_declarations_rejected(self):
        generated=ROOT/'firmware-rebuild/build/system-linked'
        manifest=generated/'API-registry-manifest.json'
        if not manifest.exists():self.skipTest('build the actual system C image first')
        proof=json.loads(manifest.read_text())
        profile=json.loads((ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json').read_text())
        self.assertEqual(proof['profile_providers'],len(profile['functions']))
        self.assertTrue(proof['C_type_self_validation']['all_profile_provider_C_declarations_and_symbolic_aliases_checked'])
        with tempfile.TemporaryDirectory(prefix='API-type-test-',dir=ROOT/'firmware-rebuild/build')as folder:
            result=run(generated,flat_sources(ROOT/'firmware-rebuild/src'),Path(folder))
            self.assertEqual(result['result'],'PASS')
            self.assertEqual(result['actual_recovered_slots_positive'],proof['recovered_C_slots'])
            self.assertEqual(result['intentional_rejections'],8)

if __name__=='__main__':unittest.main()
