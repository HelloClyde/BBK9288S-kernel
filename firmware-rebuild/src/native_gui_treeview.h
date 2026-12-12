/* SPDX-License-Identifier: Apache-2.0 - TreeView native state and list ABI. */
#ifndef NATIVE_GUI_TREEVIEW_H
#define NATIVE_GUI_TREEVIEW_H
#include "basic_controls_abi.h"
#include "native_gui_frames.h"
#include "native_scroll_services.h"
typedef struct native_tree_item TreeItem;
struct native_tree_item {signed char *text;unsigned id,flags,icon_fold,icon_unfold;TreeItem *next,*child;};
typedef struct native_tree_state {
    unsigned style,rows,row_height,item_count,visible_count,top_row,x_offset,max_width,view_width;
    TreeItem *selected,*root;
} TreeState;
typedef struct native_tree_item_input {signed char *text;unsigned id,flags,icon_fold,icon_unfold;} TreeItemInput;
_Static_assert(sizeof(TreeItem)==28&&offsetof(TreeItem,next)==20&&offsetof(TreeItem,child)==24,"SDK Tree item28");
_Static_assert(sizeof(TreeItemInput)==20&&sizeof(TreeState)==44,"Tree input20/state44");
extern volatile unsigned native_gui_tree_count_work,native_gui_tree_depth_work,native_gui_tree_max_width_work;
extern volatile unsigned native_gui_tree_ordinal_work,native_gui_tree_paint_depth_work,native_gui_tree_paint_ordinal_work;
extern volatile unsigned native_gui_tree_find_ordinal_work,native_gui_tree_item_ordinal_work;
int native_gui_GetSysCharWidth(void);
int native_gui_GetSysCharHeight(void);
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
void native_gui_FocusRect(int,int,int,int,int);
void native_gui_DrawIcon(int,int,int,int,int,int);
int native_gui_TextOutLen(int,int,int,const signed char*,int);
void native_gui_FillBox(int,int,int,int,int);
unsigned native_gui_GetWindowAdditionalData2(int);
unsigned native_gui_SetWindowAdditionalData2(int,unsigned);
int native_gui_messagebox_GetSmallSystemIcon(int);
unsigned native_runtime_signed_divide(unsigned,unsigned);
int native_gui_treeview_proc(int,int,unsigned,unsigned);
#endif
