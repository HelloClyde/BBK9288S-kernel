/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_ROS_IRQ_H
#define NATIVE_ROS_IRQ_H
#include "native_ros_sync.h"
typedef struct {
    native_ros_link link;
    native_addr32 handler;
    native_u32 enabled,mode,period_tick;
    native_u16 period_epoch,opaque26;
    native_u32 deadline;
    short deadline_epoch;
    native_u8 flags,opaque35;
} native_ros_callback;
_Static_assert(sizeof(native_ros_callback)==36,"ROS callback ABI");
_Static_assert(offsetof(native_ros_callback,handler)==8,"callback PC");
_Static_assert(offsetof(native_ros_callback,period_tick)==20,"callback period");
_Static_assert(offsetof(native_ros_callback,period_epoch)==24,"callback epoch period");
_Static_assert(offsetof(native_ros_callback,deadline)==28,"callback deadline");
_Static_assert(offsetof(native_ros_callback,deadline_epoch)==32,"callback epoch");
_Static_assert(offsetof(native_ros_callback,flags)==34,"callback flags");
extern volatile native_ros_link native_ros_callback_queue,native_ros_pending_callbacks;
extern volatile native_ros_callback * volatile native_ros_current_callback;
extern volatile native_addr32 native_ros_irq_stack;
extern volatile native_u8 native_ros_pending;
native_ros_link *native_ros_callback_insert_body(native_ros_link*);
#endif
