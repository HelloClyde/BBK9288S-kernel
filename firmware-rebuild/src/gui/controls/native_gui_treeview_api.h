/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_TREEVIEW_API_H
#define NATIVE_GUI_TREEVIEW_API_H
#include <stddef.h>
#include "native_gui_control_messages.h"
enum NativeTreeMessage {
    BBK_MSG_TV_ADDITEM=61712,
    BBK_MSG_TV_INSERTITEM=61713,
    BBK_MSG_TV_GETROOT=61714,
    BBK_MSG_TV_DELTREE=61715,
    BBK_MSG_TV_FINDITEM=61716,
    BBK_MSG_TV_GETSELITEM=61717,
    BBK_MSG_TV_CHANGESELTEXT=61718,
    BBK_MSG_TV_IDFINDING=61719
};
enum NativeTreeStyle {
    BBK_STY_TV_NOTIFY=1,
    BBK_STY_TV_WITHICON=2,
    BBK_STY_TV_ICONFORSELECT=4,
    BBK_STY_TV_FOCUS=8,
    BBK_STY_TV_SORT=16
};
enum NativeTreeFlag {
    BBK_FLAG_TVI_ROOT=1,
    BBK_FLAG_TVI_HASCHILD=2,
    BBK_FLAG_TVI_FOLD=4,
    BBK_FLAG_TVI_SELECTED=8
};
enum NativeTreeResult {
    BBK_TV_ERR=-1,
    BBK_TV_ERRSPACE=-2
};

typedef struct native_tree_item TreeItem;
struct native_tree_item {
    signed char *text;
    unsigned id,flags,icon_fold,icon_unfold;
    TreeItem *next,*child;
};
typedef struct native_tree_item_input {
    signed char *text;
    unsigned id,flags,icon_fold,icon_unfold;
} TreeItemInput;
_Static_assert(sizeof(TreeItem)==28 && offsetof(TreeItem,next)==20 &&
               offsetof(TreeItem,child)==24,"SDK Tree item");
_Static_assert(sizeof(TreeItemInput)==20 && offsetof(TreeItemInput,flags)==8 &&
               offsetof(TreeItemInput,icon_unfold)==16,"SDK Tree item input");
#endif
