"""The shadow adapter adds its actual subject without changing raw evidence."""
from pathlib import Path
import ast,copy,inspect,sys,unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from test_gui_pixels import _shadow_metadata
import gui_pixel_shadow_oracle as shadow

class PixelRecordMetadataTests(unittest.TestCase):
    def test_three_records_gain_only_actual_function_field(self):
        records=[{'label':label,'changed_field':hex(0x2740000+i*4),'changed_value':i,
            'target_after_reread':hex(0x2741000+i),'digest':'unchanged-opaque-digest-'+str(i)}
            for i,label in enumerate(['shadow-alias-pitch-y1','shadow-alias-FB-pointer','shadow-alias-enabled-flag'])]
        result={'cases':records,'counts':{'native_gui_fb2_DrawPixel':3}};before=copy.deepcopy(result)
        self.assertIsNone(_shadow_metadata(result))
        self.assertIs(result['cases'],records);self.assertEqual(result['counts'],before['counts'])
        self.assertEqual(len(result['cases']),3)
        for old,new in zip(before['cases'],result['cases']):
            self.assertEqual(new['function'],'native_gui_fb2_DrawPixel')
            self.assertEqual(set(new)-set(old),{'function'})
            self.assertEqual({k:v for k,v in new.items()if k!='function'},old)

    def test_metadata_subject_is_the_actual_shadow_invocation_target(self):
        tree=ast.parse(inspect.getsource(shadow.exercise))
        calls=[n for n in ast.walk(tree)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='trace_real']
        self.assertEqual(len(calls),1)
        self.assertIsInstance(calls[0].args[1],ast.Subscript)
        self.assertEqual(calls[0].args[1].slice.value,'native_gui_fb2_DrawPixel')

if __name__=='__main__':unittest.main()
