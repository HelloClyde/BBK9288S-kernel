"""Placement aliases must match the linked provider, not an old ROM fallback."""
from pathlib import Path
import sys,unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from oracle_provider_aliases import expand_provider_aliases

class OracleProviderAliasTests(unittest.TestCase):
    def setUp(self):
        self.spec={'functions':[{'name':'widget'}],'bindings':{'boot':'widget','second':'boot',
            'data':'0x2380000','not_a_provider':'data'}}
    def test_both_placements_get_chained_provider_aliases_only(self):
        for at in [0x2016122,0x23a6c04,0x2700000]:
            self.assertEqual(expand_provider_aliases(self.spec,{'widget':at}),{'widget':at,'boot':at,'second':at})
    def test_wrong_existing_alias_is_not_silently_replaced(self):
        with self.assertRaisesRegex(ValueError,'alias differs'):
            expand_provider_aliases(self.spec,{'widget':0x23a6c04,'boot':0x2016122})
    def test_missing_provider_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'lacks C provider'):
            expand_provider_aliases(self.spec,{})

if __name__=='__main__':unittest.main()
