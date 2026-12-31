/* SPDX-License-Identifier: Apache-2.0
 * Queue storage, notification nodes and the shared message payload. */
#ifndef NATIVE_GUI_QUEUE_H
#define NATIVE_GUI_QUEUE_H
#include "native_gui_objects.h"
#include "native_gui_queue_state.h"
struct T_MSG_MsgQueue;
typedef void (*native_gui_queue_wait_proc)(struct T_MSG_MsgQueue*,unsigned);
typedef struct {
    native_u32 flags;
    native_addr32 notify_head,notify_tail;
    native_gui_queue_wait_proc wait_proc;
    native_addr32 ring;
    int capacity,read_index,write_index;
    native_addr32 timer_windows[QUEUE_TIMER_SLOTS];
    native_u32 timer_ids[QUEUE_TIMER_SLOTS];
    native_u16 free_timer_slots;
} native_gui_queue_fields;
_Static_assert(sizeof(native_gui_queue_fields)==164,"desktop message queue span");
extern volatile native_gui_queue_fields native_gui_desktop_queue;
typedef struct {
    /* The producer writes the first four message fields and next only.
     * Recycled time and coordinates retain their previous bytes. */
    native_message payload;
    native_addr32 next;
} native_gui_notify_fields;
_Static_assert(offsetof(native_gui_queue_fields,flags)==0 &&
               offsetof(native_gui_queue_fields,notify_head)==4 &&
               offsetof(native_gui_queue_fields,notify_tail)==8,"queue state and notifications");
_Static_assert(offsetof(native_gui_queue_fields,capacity)==20 &&
               offsetof(native_gui_queue_fields,read_index)==24,"posted queue bounds");
_Static_assert(offsetof(native_gui_queue_fields,ring)==16,"queue ring");
_Static_assert(offsetof(native_gui_queue_fields,write_index)==28,"queue producer index");
_Static_assert(offsetof(native_gui_queue_fields,wait_proc)==12,"queue wait callback");
_Static_assert(offsetof(native_gui_queue_fields,timer_windows)==32,"timer windows");
_Static_assert(offsetof(native_gui_queue_fields,timer_ids)==96,"timer identifiers");
_Static_assert(offsetof(native_gui_queue_fields,free_timer_slots)==160,"free timer bitmap");
_Static_assert(offsetof(native_gui_notify_fields,payload)==0 &&
               offsetof(native_gui_notify_fields,next)==sizeof(native_message) &&
               sizeof(native_gui_notify_fields)==32,"notification queue link");
#include "native_gui_message_calls.h"
native_addr32 native_gui_internal_MessageQueue(native_addr32);
#endif
