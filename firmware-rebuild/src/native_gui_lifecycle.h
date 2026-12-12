/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_LIFECYCLE_H
#define NATIVE_GUI_LIFECYCLE_H
#include "native_gui_queue.h"
typedef struct {
    native_u32 style,exstyle;
    native_addr32 caption,menu,icon,host;
    native_proc4 callback;
    int left,top,right,bottom;
    native_u32 background,additional_data;
} native_gui_main_create;
typedef struct {
    native_gui_window_fields common;
    native_addr32 first_hosted,next_hosted,queue;
    native_u8 opaquee0[32];
} native_gui_main_fields;
_Static_assert(sizeof(native_gui_main_create)==52,"main create ABI");
_Static_assert(offsetof(native_gui_main_create,right)==36,"main create right");
_Static_assert(offsetof(native_gui_main_fields,first_hosted)==212,"hosted list");
_Static_assert(offsetof(native_gui_main_fields,queue)==220,"main queue");
_Static_assert(sizeof(native_gui_main_fields)==256,"main allocator size");
native_addr32 native_gui_internal_CheckedMainWindow(native_addr32);
unsigned native_gui_ThrowAwayMessages(native_addr32);
void native_gui_MainWindowCleanup(native_addr32);
#endif
