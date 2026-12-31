/* SPDX-License-Identifier: Apache-2.0
 * Edit, ListBox and dictionary views read the current font size directly.
 * The first two treat size as signed, the dictionary preserves its word
 * value. Keep volatile access and each caller's existing null handling.
 */
#ifndef NATIVE_GUI_FONT_CELL_H
#define NATIVE_GUI_FONT_CELL_H
#ifndef _GUIGDI_H
#include "native_gui_text_font.h"
#endif
#define GUI_FONT_SIZE_ADDR(font) ((font)+__builtin_offsetof(T_GUI_LogFont,size))
_Static_assert(sizeof(T_GUI_LogFont)==72 && GUI_FONT_SIZE_ADDR(0)==56,
               "C33 logical font size");
#endif
