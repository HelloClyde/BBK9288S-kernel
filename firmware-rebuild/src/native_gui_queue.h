/* SPDX-License-Identifier: Apache-2.0
 * Original ROM message/queue prefixes. Tail fields remain unrecovered. */
#ifndef NATIVE_GUI_QUEUE_H
#define NATIVE_GUI_QUEUE_H
#include "native_gui_objects.h"
struct T_MSG_MsgQueue;
typedef void (*native_gui_queue_wait_proc)(struct T_MSG_MsgQueue*,unsigned);
typedef struct {
    native_u32 flags;
    native_addr32 notify_head,notify_tail;
    native_gui_queue_wait_proc wait_proc;
    native_addr32 ring;
    int capacity,read_index,write_index;
    native_addr32 timer_windows[16];
    native_u32 timer_ids[16];
    native_u16 free_timer_slots;
} native_gui_queue_fields;
typedef struct {
    native_addr32 window;
    native_u32 message,wp,lp,opaque10,opaque14,opaque18;
    native_addr32 next;
} native_gui_notify_fields;
_Static_assert(offsetof(native_gui_queue_fields,ring)==16,"queue ring");
_Static_assert(offsetof(native_gui_queue_fields,write_index)==28,"queue producer index");
_Static_assert(offsetof(native_gui_queue_fields,wait_proc)==12,"queue wait callback");
_Static_assert(offsetof(native_gui_queue_fields,timer_windows)==32,"timer windows");
_Static_assert(offsetof(native_gui_queue_fields,timer_ids)==96,"timer identifiers");
_Static_assert(offsetof(native_gui_queue_fields,free_timer_slots)==160,"free timer bitmap");
_Static_assert(offsetof(native_gui_notify_fields,next)==28,"notify next");
native_addr32 native_gui_internal_MainWindow(native_addr32);
native_addr32 native_gui_internal_MessageQueue(native_addr32);
int native_gui_PostQuitMessage(native_addr32);
#endif
