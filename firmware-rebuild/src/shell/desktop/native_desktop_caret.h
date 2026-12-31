/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_DESKTOP_CARET_H
#define NATIVE_DESKTOP_CARET_H
enum NativeDesktopCaretMessage {
    DESK_CARET_CREATE=0xfe,
    DESK_CARET_DESTROY=0xff,
    DESK_CARET_BLINK=0x145
};
enum { DESK_CARET_DEFAULT_INTERVAL=200, DESK_CARET_MIN_INTERVAL=40 };
/* Retain the published RAM symbols for existing layout checks. The
 * CreateCaret, ActiveCaret and SetCaretBlinkTime messages all bind this
 * same window. The stored interval is read from NativeCaret, offset 52. */
#define DESK_CARET_WINDOW native_gui_desk_help_window
#define DESK_CARET_INTERVAL native_gui_desk_help_timeout
#endif
