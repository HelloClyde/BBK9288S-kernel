/* SPDX-License-Identifier: Apache-2.0
 * The low byte of startup IME word 1 also holds the current HDC font
 * index. Read that byte once per original lookup. The other three bytes
 * are outside the font service's RAM object.
 */
#ifndef NATIVE_HDC_FONT_STATE_H
#define NATIVE_HDC_FONT_STATE_H
#include "native_screen_layout.h"
extern unsigned char native_gui_font_last_type;
#define BBK_LAST_HDC_FONT_ADDR (BBK_DESKTOP_INIT_ADDR+__builtin_offsetof(struct BbkDesktopStartup,ime_setup[1]))
#define BBK_LAST_HDC_FONT (*(volatile __typeof__(native_gui_font_last_type) *)BBK_LAST_HDC_FONT_ADDR)
_Static_assert(BBK_LAST_HDC_FONT_ADDR==0x23806e4u && sizeof(native_gui_font_last_type)==1,"font index");
#endif
