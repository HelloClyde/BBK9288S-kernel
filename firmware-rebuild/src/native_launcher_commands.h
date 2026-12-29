/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_LAUNCHER_COMMANDS_H
#define NATIVE_LAUNCHER_COMMANDS_H
#include <stddef.h>
#include "native_gui_listbox_options.h"

/* The launcher and status window both send the list's click notification.
 * The low half identifies the control. The high half is its signal. */
enum {
    LAUNCHER_LIST_ID = 230,
    LAUNCHER_LIST_CLICK = (BBK_SIG_LB_CLICKED << 16) | LAUNCHER_LIST_ID,
    LAUNCHER_LIST_STYLE = BBK_WS_VISIBLE | BBK_WS_VSCROLL |
        BBK_STY_LB_MANUALPAINT | BBK_STY_LB_AUTOCHECK | BBK_STY_LB_USEICON |
        BBK_STY_LB_MULTICOLUMN | BBK_STY_LB_NOTIFY,

    /* guiExt.h defines HOTKEY and CALLAP relative to MSG_USER.
     * Rebuilding the active list after a scan is a private shell request. */
    LAUNCHER_MSG_HOTKEY = BBK_MSG_USER - 2,
    LAUNCHER_MSG_CALLAP = BBK_MSG_USER - 10,
    LAUNCHER_MSG_REFRESH_LIST = BBK_MSG_USER + 58
};

/* Factory builtins have separate category and row indices. These keys go
 * to select_entry with a null path, distinct from downloaded programs. */
enum {
    LAUNCHER_MEDIA_CATEGORY = 8,
    LAUNCHER_TOOLS_CATEGORY = 9,
    LAUNCHER_ENTRY_MEDIA = LAUNCHER_MEDIA_CATEGORY << 16,
    LAUNCHER_ENTRY_TIME = (LAUNCHER_TOOLS_CATEGORY << 16) | 3,
    LAUNCHER_ENTRY_USB = (LAUNCHER_TOOLS_CATEGORY << 16) | 4
};
_Static_assert(LAUNCHER_LIST_CLICK==0x700e6 && LAUNCHER_LIST_STYLE==0x0808e201,
               "launcher control contract");
_Static_assert(sizeof(lb_item_info)==16 && offsetof(lb_item_info,insert_position)==0 &&
               offsetof(lb_item_info,string)==4 && offsetof(lb_item_info,check_mark)==8 &&
               offsetof(lb_item_info,icon)==12, "launcher and listbox must share the SDK item");
#endif

