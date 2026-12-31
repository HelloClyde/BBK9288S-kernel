/* SPDX-License-Identifier: Apache-2.0 - TreeView native state and list ABI. */
#ifndef NATIVE_GUI_TREEVIEW_H
#define NATIVE_GUI_TREEVIEW_H
#include "basic_controls_abi.h"
#include "native_builtin_control_classes.h"
#include "native_gui_frames.h"
#include "native_scroll_services.h"
#include "native_gui_treeview_api.h"
typedef struct native_tree_state {
    unsigned style,rows,row_height,item_count,visible_count,top_row,x_offset,max_width,view_width;
    TreeItem *selected,*root;
} TreeState;
_Static_assert(sizeof(TreeState)==44 && offsetof(TreeState,selected)==36 &&
               offsetof(TreeState,root)==40,"Tree selection and root");
extern volatile unsigned native_gui_tree_count_work,native_gui_tree_depth_work,native_gui_tree_max_width_work;
extern volatile unsigned native_gui_tree_ordinal_work,native_gui_tree_paint_depth_work,native_gui_tree_paint_ordinal_work;
extern volatile unsigned native_gui_tree_find_ordinal_work,native_gui_tree_item_ordinal_work;
#include "native_gui_system_font_metrics.h"
unsigned native_gui_tree_Init(unsigned,unsigned,unsigned);
unsigned native_gui_tree_FindParentNode(unsigned,unsigned);
unsigned native_gui_tree_FindParent(unsigned,unsigned);
unsigned native_gui_tree_FindPrevious(unsigned,unsigned);
unsigned native_gui_tree_CountVisibleNode(unsigned,unsigned);
unsigned native_gui_tree_CountVisible(unsigned);
unsigned native_gui_tree_DepthNode(unsigned,unsigned,unsigned);
unsigned native_gui_tree_Depth(unsigned,unsigned);
unsigned native_gui_tree_MeasureNode(unsigned,unsigned,unsigned);
unsigned native_gui_tree_Measure(unsigned);
void native_gui_tree_FreeNode(unsigned,unsigned);
void native_gui_tree_DeleteItem(unsigned,unsigned);
void native_gui_tree_Destroy(unsigned);
unsigned native_gui_tree_FindTextNode(unsigned,unsigned);
unsigned native_gui_tree_FindText(unsigned,unsigned);
unsigned native_gui_tree_FindID(unsigned,unsigned,unsigned,unsigned);
unsigned native_gui_tree_CountBranch(unsigned,unsigned,unsigned);
unsigned native_gui_tree_PreviousSpan(unsigned,unsigned);
unsigned native_gui_tree_FollowingSpan(unsigned,unsigned);
void native_gui_tree_InsertNode(unsigned,unsigned,unsigned);
unsigned native_gui_tree_FindByOrdinalNode(unsigned,unsigned,unsigned);
unsigned native_gui_tree_FindByOrdinal(unsigned,unsigned);
unsigned native_gui_tree_ItemOrdinalNode(unsigned,unsigned,unsigned);
unsigned native_gui_tree_ItemOrdinal(unsigned,unsigned);
void native_gui_tree_DrawItem(unsigned,unsigned,int,int,unsigned,unsigned,unsigned);
void native_gui_tree_PaintWalk(unsigned,unsigned,unsigned,int,int,unsigned,unsigned);
unsigned native_gui_tree_UpdateVScroll(unsigned,unsigned,unsigned);
unsigned native_gui_tree_UpdateHScroll(unsigned,unsigned,unsigned);
void native_gui_tree_Paint(unsigned,unsigned,unsigned,unsigned);
#include "native_gui_focus_rect_api.h"
void native_gui_DrawIcon(int,int,int,int,int,int);
#include "native_gui_text_calls.h"
#include "native_gui_fillbox.h"
#include "native_gui_window_calls.h"
int native_gui_messagebox_GetSmallSystemIcon(int);
#include "native_runtime_integer.h"
#endif
