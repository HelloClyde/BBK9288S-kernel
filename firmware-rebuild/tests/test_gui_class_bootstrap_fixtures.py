"""Widget class fixture addresses follow proven per-placement C aliases."""
from pathlib import Path
import sys,unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from oracle_provider_aliases import expand_provider_aliases
from test_gui_window_classes import _bootstrap_targets
import test_gui_window_paint_text as paint
import test_gui_window_input_scroll as input_scroll

class ClassBootstrapFixtureTests(unittest.TestCase):
    def test_original_fixture_addresses_remain_identical_without_new_providers(self):
        for stage in ['init','end']:
            native=[0x2000000+4*i for i in range(10)]
            self.assertEqual(_bootstrap_targets({},stage,native),native)

    def test_both_recovered_widget_pairs_follow_all_three_placements(self):
        names={'init':['native_gui_static_register','native_gui_button_register'],
               'end':['native_gui_static_unregister','native_gui_button_unregister']}
        spec={'functions':[{'name':n}for table in names.values()for n in table],
              'bindings':{'native_gui_class_widget_'+stage+'_'+str(i):n for stage,table in names.items()for i,n in enumerate(table)}}
        for base in [0x2000000,0x2396000,0x2700000]:
            raw={n:base+16*i for i,n in enumerate(n for table in names.values()for n in table)}
            mapping=expand_provider_aliases(spec,raw)
            for stage in ['init','end']:
                native=[0x2080000+32*i for i in range(10)];actual=_bootstrap_targets(mapping,stage,native)
                self.assertEqual(len(actual),10)
                self.assertEqual(actual[:2],[raw[n]for n in names[stage]])
                self.assertEqual(actual[2:],native[2:])

    def test_screen_to_client_and_existing_color_boundaries_use_C_aliases(self):
        aliases={'native_gui_backend_ScreenToClient':'native_gui_ScreenToClient',
                 'native_gui_backend_SetPenColor':'native_gui_SetPenColor',
                 'native_gui_backend_SetBkColor':'native_gui_SetBkColor'}
        spec={'functions':[{'name':n}for n in aliases.values()],'bindings':aliases}
        for base in [0x2000000,0x2396000,0x2700000]:
            raw={n:base+16*i for i,n in enumerate(aliases.values())};mapping=expand_provider_aliases(spec,raw)
            self.assertEqual(paint._backend(mapping,'ScreenToClient'),raw['native_gui_ScreenToClient'])
            self.assertEqual(paint._backend(mapping,'Pen'),raw['native_gui_SetPenColor'])
            self.assertEqual(paint._backend(mapping,'BkColor'),raw['native_gui_SetBkColor'])
            self.assertEqual(input_scroll._backend(mapping,'Pen'),raw['native_gui_SetPenColor'])
            # This is a distinct, still-native boundary, even if a different
            # ClientToScreen provider is present in the same mapping.
            mapping['native_gui_ClientToScreen']=base+0x100
            self.assertEqual(paint._backend(mapping,'ClientToScreen'),paint.IMPORTS['ClientToScreen'])

if __name__=='__main__':unittest.main()
