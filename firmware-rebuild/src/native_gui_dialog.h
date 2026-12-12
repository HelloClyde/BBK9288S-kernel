/* SPDX-License-Identifier: Apache-2.0
 * Layout checked against factory accesses and the pinned SDK GUI types. */
#ifndef NATIVE_GUI_DIALOG_H
#define NATIVE_GUI_DIALOG_H
#include "native_gui_control.h"
typedef struct {
    native_addr32 class_name;
    unsigned style;
    int x,y,width,height,id;
    native_addr32 caption;
    unsigned additional_data,exstyle;
} native_gui_control_data;
typedef struct {
    unsigned style,exstyle;
    int x,y,width,height;
    native_addr32 caption,icon,menu;
    int control_count;
    native_addr32 controls,additional_data;
} native_gui_dialog_template;
_Static_assert(sizeof(native_gui_control_data)==40,"dialog control record");
_Static_assert(sizeof(native_gui_dialog_template)==48,"dialog template");
_Static_assert(offsetof(native_gui_dialog_template,additional_data)==44,"dialog end-result pointer");
unsigned native_gui_IsMainWindow(native_addr32);
unsigned native_gui_EnableWindow(native_addr32,unsigned);
native_addr32 native_gui_GetWindowAdditionalData(native_addr32);
unsigned native_gui_GetWindowElementColor(unsigned);
native_addr32 native_gui_GetNextDlgTabItem(native_addr32,native_addr32,unsigned);
void native_gui_DestroyAllControls(native_addr32);
unsigned native_gui_EndDialog(native_addr32,unsigned);
#endif
