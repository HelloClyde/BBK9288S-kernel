"""Reject the reproduced font collision and exact pixel/heap/stack collisions."""
from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from file_dialog_layout import STATE_BASE,STATE_BYTES,MAX_COMPARED,validate_layout
class LayoutTests(unittest.TestCase):
    def test_current_full_scratch_and_long_tail_are_disjoint(self):
        result=validate_layout(live_heap=(0x2748000,0x274f000),module={'address':'0x2396000','bytes':212240})
        self.assertEqual(result['owned'][0]['start'],'0x2780000')
        self.assertEqual(result['maximum_ordinary_path_comparison_bytes'],66562)
        self.assertEqual((STATE_BASE,STATE_BYTES,MAX_COMPARED),(0x2780000,0x11000,66562))
    def test_old_base_overwrites_live_fonts(self):
        with self.assertRaisesRegex(ValueError,'live-font-arena'):validate_layout(state_base=0x27b0000)
    def test_whole_font_arena_and_all_actual_pixel_planes_protected(self):
        for at in (0x27b0000,0x27b3000,0x27b4000,0x27b7000,0x27ba000):
            with self.subTest(address=hex(at)),self.assertRaises(ValueError):validate_layout(state_base=at)
    def test_live_heap_and_real_caller_stack_protected(self):
        with self.assertRaisesRegex(ValueError,'actual-live-heap'):validate_layout(live_heap=(STATE_BASE,STATE_BASE+0x1000))
        with self.assertRaisesRegex(ValueError,'caller-stack'):validate_layout(state_base=0x27ef000)
    def test_FS_windows_and_node_tail_protected(self):
        for at in (0x2740000,0x2760000,0x27d0000):
            with self.subTest(address=hex(at)),self.assertRaises(ValueError):validate_layout(state_base=at)
    def test_shrinking_extent_cannot_hide_long_path_tail(self):
        with self.assertRaisesRegex(ValueError,'exact FileDialog'):validate_layout(state_bytes=0x1000)
if __name__=='__main__':unittest.main()
