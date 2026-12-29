/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_ROS_OBJECTS_H
#define NATIVE_ROS_OBJECTS_H
#include "native_ros_flag_calls.h"
#include "native_ros_irq.h"
/* Service IDs 1..8 index eight contiguous records in each RAM bank. */
typedef struct {
    native_ros_link wait;
    unsigned pattern,requested;
    native_u8 mode,opaque17[3];
} ros_event_flag;
#include "native_ros_mail_message.h"
typedef struct { native_ros_link wait; ros_mail_message *messages; } ros_mailbox;
typedef struct {
    native_ros_link receivers,senders;
    native_addr32 begin,end,read,write;
    int maximum;
    native_u8 empty,opaque37[3];
} message_buffer;
_Static_assert(sizeof(message_buffer)==40,"ROS message-buffer ABI");
_Static_assert(offsetof(message_buffer,empty)==36,"ROS message-buffer empty byte");
typedef struct {
    native_ros_link wait;
    native_addr32 start,end,frontier,table_low;
    unsigned count,fixed_size;
} ros_pool;
extern volatile native_ros_link native_ros_ready_queues[8];
extern volatile ros_mailbox native_ros_init_records12[8];
extern volatile native_ros_semaphore native_ros_semaphores[8];
extern volatile ros_event_flag native_ros_init_records20[8];
extern volatile message_buffer native_ros_init_records40[8];
extern volatile ros_pool native_ros_init_pool_a[8];
extern volatile ros_pool native_ros_init_pool_b[8];
extern volatile native_ros_sync_task native_ros_first_task[8];
extern volatile native_ros_callback native_ros_init_cyclic[8];
extern volatile native_ros_callback native_ros_init_alarm[8];
#endif
