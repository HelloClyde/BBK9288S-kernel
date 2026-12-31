/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_COMBO_PROTOCOL_H
#define NATIVE_GUI_COMBO_PROTOCOL_H
#include "native_gui_window_style.h"
#include "native_gui_listbox_options.h"

/* Per-control halfword. The stock MSG_CB_GETDROPPEDSTATE reader masks
 * bit zero. The popup input path sets and clears bit five independently.
 * Do not infer that the query is a visibility test. */
enum NativeComboFlag {
    NATIVE_COMBO_QUERY_BIT=1,
    NATIVE_COMBO_POPUP_BIT=0x20
};
enum NativeComboChild {
    NATIVE_COMBO_EDIT_ID=100,
    NATIVE_COMBO_LIST_ID=101
};
enum NativeComboNotification {
    BBK_SIG_CB_SELCHANGE=1,
    BBK_SIG_CB_SELENDOK=9,
    BBK_SIG_CB_SELENDCANCEL=10,
    BBK_SIG_CB_EDITMAXTEXT=11
};
enum NativeComboStyle {
    BBK_STY_CB_SIMPLE=1,
    BBK_STY_CB_READONLY=0x8000
};
enum NativeComboWindowAction {
    BBK_MWM_ICONX=6,
    BBK_MWM_ICONY=7
};
#endif
