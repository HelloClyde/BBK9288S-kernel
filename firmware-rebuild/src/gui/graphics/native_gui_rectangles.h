/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_RECTANGLES_H
#define NATIVE_GUI_RECTANGLES_H
typedef struct native_gui_rectangle { int left,top,right,bottom; } native_gui_rectangle;
extern volatile native_gui_rectangle native_gui_desktop_outer;
extern volatile native_gui_rectangle native_gui_visible_desktop;
_Static_assert(sizeof(native_gui_rectangle)==16 && __builtin_offsetof(native_gui_rectangle,bottom)==12,
               "Desktop rectangle layout");
int native_gui_PtInRect(const volatile native_gui_rectangle *,int,int);
#endif
