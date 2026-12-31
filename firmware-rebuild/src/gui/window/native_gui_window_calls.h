/* SPDX-License-Identifier: Apache-2.0
 * Native C33 control services. Window and string addresses are 32-bit
 * words. The second data slot uses the original signed handle argument. */
#ifndef NATIVE_GUI_WINDOW_CALLS_H
#define NATIVE_GUI_WINDOW_CALLS_H

unsigned native_gui_CreateWindowEx(unsigned class_name, unsigned caption, unsigned style,
    unsigned exstyle, unsigned id, int x, int y, int width, int height,
    unsigned parent, unsigned additional_data);
#include "native_gui_window_lifecycle_api.h"
unsigned native_gui_GetDlgItem(unsigned window, unsigned id);
unsigned native_gui_GetClientRect(unsigned window, unsigned *bounds);

/* GetMainWinMetrics in the SDK GUI table, shared by editors, dialogs and menus. */
enum { BBK_MWM_BORDER = 2 };
int native_gui_messagebox_GetMainWinMetrics(int index);

unsigned native_gui_GetWindowAdditionalData(unsigned window);
unsigned native_gui_GetWindowAdditionalData2(int window);
unsigned native_gui_SetWindowAdditionalData2(int window, unsigned value);

unsigned native_gui_caption_alloc(int length);
void native_gui_caption_free(unsigned text);
#endif
