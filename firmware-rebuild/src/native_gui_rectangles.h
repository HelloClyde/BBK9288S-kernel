/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_RECTANGLES_H
#define NATIVE_GUI_RECTANGLES_H
typedef struct native_gui_rectangle { int left,top,right,bottom; } native_gui_rectangle;
int native_gui_PtInRect(const volatile native_gui_rectangle *,int,int);
#endif
