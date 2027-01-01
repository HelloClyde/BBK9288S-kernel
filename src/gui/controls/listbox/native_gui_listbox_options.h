/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_LISTBOX_OPTIONS_H
#define NATIVE_GUI_LISTBOX_OPTIONS_H
#include "native_gui_window_style.h"
#include "native_gui_selection_messages.h"

enum NativeListStyle {
    BBK_STY_LB_NOTIFY=1,
    BBK_STY_LB_SORT=2,
    BBK_STY_LB_MULTIPLESEL=8,
    BBK_STY_LB_MULTICOLUMN=0x200,
    BBK_STY_LB_CHECKBOX=0x1000,
    BBK_STY_LB_USEICON=0x2000,
    BBK_STY_LB_AUTOCHECK=0x4000,
    BBK_STY_LB_MANUALPAINT=0x8000,
    BBK_STY_LB_NOCHARFIND=0x10000,
    BBK_STY_LB_NOHSCROLL=0x20000
};
enum NativeListSignal {
    BBK_SIG_LB_ERRSPACE=-2,
    BBK_SIG_LB_SELCHANGE=1,
    BBK_SIG_LB_SETFOCUS=4,
    BBK_SIG_LB_KILLFOCUS=5,
    BBK_SIG_LB_CLICKCHECKMARK=6,
    BBK_SIG_LB_CLICKED=7,
    BBK_SIG_LB_MOVETOLEFT=8
};
enum NativeListCheck {
    BBK_FLAG_CM_BLANK=0,
    BBK_FLAG_CM_CHECKED=1,
    BBK_FLAG_CM_PARTCHECKED=2
};
/* Each item stores selection in bit zero. Its check code occupies bits
 * 4..7. Reading prefers CHECKED if both supported bits are set. Toggling
 * compares the complete nibble before changing just those four bits. */
enum NativeListItemFlags {
    NATIVE_LIST_SELECTED=1,
    NATIVE_LIST_CHECKED=0x10,
    NATIVE_LIST_PARTIAL=0x20,
    NATIVE_LIST_CHECK_MASK=0xf0
};
/* SETFOCUS tests this bit, KILLFOCUS clears it. The original SETFOCUS
 * handler does not set it, so this is not a live focus indicator. */
enum NativeListFocusFlags { NATIVE_LIST_FOCUS_GUARD=1 };

typedef struct native_listbox_item_info {
    int insert_position;
    unsigned char *string;
    int check_mark,icon;
} lb_item_info;
#endif
