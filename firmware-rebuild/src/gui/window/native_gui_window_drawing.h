/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_WINDOW_DRAWING_H
#define NATIVE_GUI_WINDOW_DRAWING_H
#include "native_gui_rectangles.h"

unsigned native_gui_SetPenColor(int hdc,unsigned color);
unsigned native_gui_SetBkColor(int hdc,unsigned color);
void native_gui_ScreenToClient(int hwnd,int *x,int *y);

/* Internal DC pointer ABI for ClipRectIntersect, GUI table offset 0x3e0.
 * The region must be intersected with the existing logical and effective clips. */
struct native_gui_device_context;
void native_gui_ClipRectIntersect(volatile struct native_gui_device_context *dc,
                                  const volatile native_gui_rectangle *rect);
#endif
