/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_CONTROL_H
#define NATIVE_GUI_CONTROL_H
#include "native_gui_lifecycle.h"
typedef struct {
    native_u8 opaque00[16];
    native_u32 class_flags,background;
    native_proc4 callback;
} native_gui_control_class_prefix;
typedef struct {
    native_gui_window_fields common;
    native_addr32 previous_sibling;
    native_addr32 window_class;
} native_gui_control_fields;
_Static_assert(offsetof(native_gui_control_class_prefix,callback)==24,"class callback");
_Static_assert(offsetof(native_gui_control_fields,window_class)==216,"control class");
_Static_assert(offsetof(native_gui_control_fields,previous_sibling)==212,"control previous sibling");
_Static_assert(sizeof(native_gui_control_fields)==220,"control allocator size");
unsigned native_gui_IsControl(native_addr32);
native_addr32 native_gui_GetParent(native_addr32);
unsigned native_gui_IsWindowVisible(native_addr32);
void native_gui_UpdateWindow(native_addr32,unsigned);
#endif
