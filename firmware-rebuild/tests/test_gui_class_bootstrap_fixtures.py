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

    def test_all_named_widgets_without_numbered_aliases(self):
        kinds=('static','button','edit','progressbar','listbox','multiedit','toolbar','combobox','treeview','gif')
        original=list(range(10))
        for stage,action in [('init','register'),('end','unregister')]:
            for base in (0x2000000,0x2396000,0x2700000):
                mapping={'native_gui_'+kind+'_'+action:base+16*i for i,kind in enumerate(kinds)}
                self.assertEqual(_bootstrap_targets(mapping,stage,original),list(mapping.values()))
                mapping['native_gui_class_widget_'+stage+'_3']=base+4
                with self.assertRaisesRegex(ValueError,'inconsistent class binding'):
                    _bootstrap_targets(mapping,stage,original)
        with self.assertRaisesRegex(ValueError,'fixture count'):
            _bootstrap_targets({},'init',original[:-1])

    def test_window_drawing_uses_real_providers_with_or_without_legacy_aliases(self):
        aliases={'native_gui_backend_SelectClipRect':'native_gui_ClipRectIntersect',
                 'native_gui_backend_ScreenToClient':'native_gui_ScreenToClient',
                 'native_gui_backend_SetPenColor':'native_gui_SetPenColor',
                 'native_gui_backend_SetBkColor':'native_gui_SetBkColor'}
        spec={'functions':[{'name':n}for n in aliases.values()],'bindings':aliases}
        for base in [0x2000000,0x2396000,0x2700000]:
            raw={n:base+16*i for i,n in enumerate(aliases.values())};mapping=expand_provider_aliases(spec,raw)
            self.assertEqual(paint._backend(mapping,'ScreenToClient'),raw['native_gui_ScreenToClient'])
            self.assertEqual(paint._backend(mapping,'Pen'),raw['native_gui_SetPenColor'])
            self.assertEqual(paint._backend(mapping,'BkColor'),raw['native_gui_SetBkColor'])
            self.assertEqual(input_scroll._backend(mapping,'Pen'),raw['native_gui_SetPenColor'])
            for table in (raw,mapping):
                self.assertEqual(paint._backend(table,'SelectClip'),raw['native_gui_ClipRectIntersect'])
                self.assertEqual(paint._backend(table,'ScreenToClient'),raw['native_gui_ScreenToClient'])
                self.assertEqual(paint._backend(table,'Pen'),raw['native_gui_SetPenColor'])
                self.assertEqual(paint._backend(table,'BkColor'),raw['native_gui_SetBkColor'])
                self.assertEqual(input_scroll._backend(table,'Pen'),raw['native_gui_SetPenColor'])
            # Selecting a new clip region and intersecting an existing region
            # use different SDK entries. A lookup for one cannot replace the other.
            self.assertEqual(paint._backend({'native_gui_SelectClipRect':base},'SelectClip'),paint.IMPORTS['SelectClip'])
            self.assertEqual(paint._backend({'native_gui_WindowToScreen':base},'ClientToScreen'),base)
            mapping['native_gui_ClientToScreen']=base+0x100
            self.assertEqual(paint._backend(mapping,'ClientToScreen'),paint.IMPORTS['ClientToScreen'])

if __name__=='__main__':unittest.main()
