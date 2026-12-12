"""Unified normal producer/consumer chain after real Font/GC/DC construction."""
from gc_frames_natural_chain import run
FAMILY_FUNCTIONS=('native_gui_Draw3DUpFrame','native_gui_Draw3DControlFrame','native_gui_FillBoxWithBitmap','native_gui_TextOutLen')
VOID_CONTRACTS=FAMILY_FUNCTIONS[:3]
SOURCE_GROUP=('gui_gc_lifecycle.c','gui_gc_palette.c','gui_frames.c','gui_gdi_outlines.c','gui_font_registry.c')
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':4,'function_calls':4,'input_domain_observations':0}}
def exercise(guests,lookup,out):return run(guests,lookup,out)
