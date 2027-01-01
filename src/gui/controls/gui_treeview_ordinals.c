/* SPDX-License-Identifier: Apache-2.0 - visible depth-first Tree ordinals. */
#include "native_gui_treeview.h"
FN(native_gui_tree_FindByOrdinalNode)
unsigned native_gui_tree_FindByOrdinalNode(unsigned address,unsigned wanted,unsigned before)
{
    volatile TreeItem *item=(volatile TreeItem*)address;
    native_gui_tree_find_ordinal_work=before+1;
    if(native_gui_tree_find_ordinal_work==wanted)return address;
    if(!item->child||(item->flags&BBK_FLAG_TVI_FOLD))return 0;
    unsigned found=0;
    for(volatile TreeItem *child=item->child;child;child=child->next){
        found=native_gui_tree_FindByOrdinalNode((unsigned)child,wanted,native_gui_tree_find_ordinal_work);
        if(found)break;
    }
    return found;
}
FN(native_gui_tree_FindByOrdinal)
unsigned native_gui_tree_FindByOrdinal(unsigned address,unsigned wanted)
{
    volatile TreeState *state=(volatile TreeState*)address;
    return state->root?native_gui_tree_FindByOrdinalNode((unsigned)state->root,wanted,0):0;
}
FN(native_gui_tree_ItemOrdinalNode)
unsigned native_gui_tree_ItemOrdinalNode(unsigned address,unsigned wanted,unsigned before)
{
    volatile TreeItem *item=(volatile TreeItem*)address;
    native_gui_tree_item_ordinal_work=before+1;
    if(address==wanted)return native_gui_tree_item_ordinal_work;
    if(!item->child||(item->flags&BBK_FLAG_TVI_FOLD))return 0;
    unsigned found=0;
    for(volatile TreeItem *child=item->child;child;child=child->next){
        found=native_gui_tree_ItemOrdinalNode((unsigned)child,wanted,native_gui_tree_item_ordinal_work);
        if(found)break;
    }
    return found;
}
FN(native_gui_tree_ItemOrdinal)
unsigned native_gui_tree_ItemOrdinal(unsigned address,unsigned wanted)
{
    volatile TreeState *state=(volatile TreeState*)address;
    return wanted?native_gui_tree_ItemOrdinalNode((unsigned)state->root,wanted,0):0;
}

/* Existing GUI initialization owns all writes, including cold startup. */
__attribute__((used,aligned(4),section(".bss.native_gui_tree_count_work")))
__typeof__(native_gui_tree_count_work) native_gui_tree_count_work;
_Static_assert(sizeof(native_gui_tree_count_work)==4,"native_gui_tree_count_work RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_tree_depth_work")))
__typeof__(native_gui_tree_depth_work) native_gui_tree_depth_work;
_Static_assert(sizeof(native_gui_tree_depth_work)==4,"native_gui_tree_depth_work RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_tree_max_width_work")))
__typeof__(native_gui_tree_max_width_work) native_gui_tree_max_width_work;
_Static_assert(sizeof(native_gui_tree_max_width_work)==4,"native_gui_tree_max_width_work RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_tree_ordinal_work")))
__typeof__(native_gui_tree_ordinal_work) native_gui_tree_ordinal_work;
_Static_assert(sizeof(native_gui_tree_ordinal_work)==4,"native_gui_tree_ordinal_work RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_tree_paint_depth_work")))
__typeof__(native_gui_tree_paint_depth_work) native_gui_tree_paint_depth_work;
_Static_assert(sizeof(native_gui_tree_paint_depth_work)==4,"native_gui_tree_paint_depth_work RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_tree_paint_ordinal_work")))
__typeof__(native_gui_tree_paint_ordinal_work) native_gui_tree_paint_ordinal_work;
_Static_assert(sizeof(native_gui_tree_paint_ordinal_work)==4,"native_gui_tree_paint_ordinal_work RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_tree_find_ordinal_work")))
__typeof__(native_gui_tree_find_ordinal_work) native_gui_tree_find_ordinal_work;
_Static_assert(sizeof(native_gui_tree_find_ordinal_work)==4,"native_gui_tree_find_ordinal_work RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_tree_item_ordinal_work")))
__typeof__(native_gui_tree_item_ordinal_work) native_gui_tree_item_ordinal_work;
_Static_assert(sizeof(native_gui_tree_item_ordinal_work)==4,"native_gui_tree_item_ordinal_work RAM extent");
