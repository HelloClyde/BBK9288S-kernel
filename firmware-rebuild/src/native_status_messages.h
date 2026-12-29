/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_STATUS_MESSAGES_H
#define NATIVE_STATUS_MESSAGES_H
#include "native_desktop_messages.h"
#include "native_gui_selection_messages.h"

/* Notifications sent to the foreground application or its input window.
 * These are the public guiExt.h messages. */
enum NativeStatusNotification {
    BBK_MSG_SETTING = BBK_MSG_USER-4,
    BBK_MSG_SPEAK = BBK_MSG_USER-6,
    BBK_MSG_IME = BBK_MSG_USER-7,
    BBK_MSG_IMECHANGE = BBK_MSG_USER-9
};

/* Only the receiving status procedure interprets these as repaint requests.
 * Some SDK messages for other windows reuse the same numbers. */
enum NativeStatusRepaint {
    STATUS_REDRAW_START = BBK_MSG_USER+52,
    STATUS_REDRAW_POWER_OR_CLOCK = BBK_MSG_USER+56,
    STATUS_REDRAW_BACKLIGHT = BBK_MSG_USER+57
};

enum NativeStatusTimers {
    STATUS_TIMER_ID = 13,
    STATUS_TIMER_INTERVAL = 400,
    USB_PANEL_TIMER_INTERVAL = 12000
};

enum { USB_PANEL_TOPMOST = 8 };
_Static_assert(STATUS_REDRAW_START == 0x834 &&
               STATUS_REDRAW_POWER_OR_CLOCK == 0x838 &&
               STATUS_REDRAW_BACKLIGHT == 0x839, "private status window requests");
#endif

