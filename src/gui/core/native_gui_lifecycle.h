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
    native_gui_region_fields visible;
    native_u32 visible_version;
} native_gui_main_fields;
_Static_assert(sizeof(native_gui_main_create)==52,"main create ABI");
#define MAIN_CREATE_AT(member,offset) _Static_assert(offsetof(native_gui_main_create,member)==offset,"main create " #member)
MAIN_CREATE_AT(style,0);
MAIN_CREATE_AT(exstyle,4);
MAIN_CREATE_AT(caption,8);
MAIN_CREATE_AT(menu,12);
MAIN_CREATE_AT(icon,16);
MAIN_CREATE_AT(host,20);
MAIN_CREATE_AT(callback,24);
MAIN_CREATE_AT(left,28);
MAIN_CREATE_AT(top,32);
MAIN_CREATE_AT(right,36);
MAIN_CREATE_AT(bottom,40);
MAIN_CREATE_AT(background,44);
MAIN_CREATE_AT(additional_data,48);
#undef MAIN_CREATE_AT
/* The offset-only desktop view and typed main-window allocation share
 * the same host links and queue slot. A control ends before that slot. */
_Static_assert(offsetof(native_gui_main_fields,first_hosted)==
               offsetof(struct NativeWindowFields,link.main.first_hosted) &&
               offsetof(native_gui_main_fields,next_hosted)==
               offsetof(struct NativeWindowFields,link.main.next_hosted) &&
               offsetof(native_gui_main_fields,queue)==
               offsetof(struct NativeWindowFields,link.main.queue),"main window links");
_Static_assert(__builtin_types_compatible_p(__typeof__(((native_gui_main_create *)0)->callback),
               __typeof__(((native_gui_main_fields *)0)->common.callback)),"main callback ABI");
_Static_assert(offsetof(native_gui_main_fields,visible)==224 &&
               offsetof(native_gui_main_fields,visible_version)==252,"visible clipping state");
_Static_assert(sizeof(native_gui_main_fields)==256,"main allocator size");
#include "native_gui_message_calls.h"
#endif
