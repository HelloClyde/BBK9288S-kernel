/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_MODAL_LAYOUT_H
#define NATIVE_MODAL_LAYOUT_H
#include "native_gui_selection_messages.h"
#include "native_desktop_messages.h"

/* The tip window passes a delta of 150 for its right edge but 99 for
 * the bottom edge. Keep these deltas separate from the 150x100 image. */
enum NativeDailyTipLayout {
    TIP_IMAGE_WIDTH = 150, TIP_IMAGE_HEIGHT = 100,
    TIP_RIGHT_DELTA = TIP_IMAGE_WIDTH, TIP_BOTTOM_DELTA = TIP_IMAGE_HEIGHT-1,
    TIP_FIRST_X = 16, TIP_SECOND_X = 56, TIP_BUTTON_Y = 72,
    TIP_BUTTON_WIDTH = 39, TIP_BUTTON_HEIGHT = 19,
    TIP_FIRST_RIGHT = TIP_FIRST_X+TIP_BUTTON_WIDTH-1,
    TIP_BUTTON_BOTTOM = TIP_BUTTON_Y+TIP_BUTTON_HEIGHT-1,
    TIP_BUTTON_COUNT = 3, TIP_BUTTON_ROWS = 1, TIP_LAST_INDEX = TIP_BUTTON_COUNT-1,
    TIP_ACTION_DISABLE = 0, TIP_ACTION_NEXT = 1, TIP_ACTION_CLOSE = 2,
    TIP_PAGE_COUNT = 17, TIP_TOPMOST = 8
};

/* The help control class comes from GuiBank_startup_text.help_class.
 * The bounds reported by GetClientRect include the last pixel. */
enum NativeHelpLayout {
    HELP_WINDOW_STYLE = BBK_WS_VISIBLE | BBK_WS_CAPTION,
    HELP_EDIT_CENTER = 1,
    HELP_EDIT_STYLE = BBK_WS_VISIBLE | BBK_WS_THINFRAME | BBK_WS_VSCROLL |
        BBK_STY_EDIT_READONLY | BBK_STY_EDIT_AUTOWRAP | HELP_EDIT_CENTER,
    HELP_EDIT_ID = 120, HELP_STATUS_HEIGHT = 20,
    HELP_NCLBUTTONUP = BBK_MSG_LBUTTONUP + DESK_MSG_NCMOUSEOFF
};
_Static_assert(TIP_FIRST_RIGHT == 54 && TIP_BUTTON_BOTTOM == 90 &&
               TIP_SECOND_X == 56 && TIP_BUTTON_COUNT == 3, "daily tip grid");
_Static_assert(HELP_WINDOW_STYLE == 0x28000000u &&
               HELP_EDIT_STYLE == 0x08182801u, "help window style words");
#endif

