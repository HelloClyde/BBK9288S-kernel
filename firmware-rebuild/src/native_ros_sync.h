/* SPDX-License-Identifier: Apache-2.0
 * Factory ROS queue/semaphore ABI, recovered from the pinned 20060802 image.
 * Only verified fields are named. Scheduling/context frames remain separate.
 */
#ifndef NATIVE_ROS_SYNC_H
#define NATIVE_ROS_SYNC_H
#include "native_subsystems.h"
typedef struct native_ros_link {
    struct native_ros_link *next,*previous;
} native_ros_link;
typedef struct {
    native_ros_link ready_or_wait,timer;
    native_addr32 saved_sp;
    native_addr32 stack_top;
    native_addr32 entry;
    native_u8 opaque28[24];
    native_u32 deadline;
    short epoch;
    native_u16 wake_count;
    union {
        struct { signed char priority; native_u8 initial_priority,context_flags,state; };
        native_u32 priority_and_state;
    };
    native_u16 wait_flags;
    native_u8 opaque66[2];
    native_u32 saved_psr;
} native_ros_sync_task;
typedef struct {
    native_ros_link wait;
    native_u8 maximum,count,opaque10[2];
} native_ros_semaphore;
_Static_assert(sizeof(native_ros_link)==8,"ROS link ABI");
_Static_assert(sizeof(native_ros_sync_task)==72,"ROS task ABI");
_Static_assert(offsetof(native_ros_sync_task,saved_sp)==16,"ROS SP");
_Static_assert(offsetof(native_ros_sync_task,stack_top)==20,"ROS stack top");
_Static_assert(offsetof(native_ros_sync_task,entry)==24,"ROS task entry");
_Static_assert(offsetof(native_ros_sync_task,deadline)==52,"ROS deadline");
_Static_assert(offsetof(native_ros_sync_task,epoch)==56,"ROS epoch");
_Static_assert(offsetof(native_ros_sync_task,wake_count)==58,"ROS wake counter");
_Static_assert(offsetof(native_ros_sync_task,priority)==60,"ROS priority");
_Static_assert(offsetof(native_ros_sync_task,initial_priority)==61,"ROS initial priority");
_Static_assert(offsetof(native_ros_sync_task,priority_and_state)==60,"ROS native state word");
_Static_assert(offsetof(native_ros_sync_task,state)==63,"ROS state");
_Static_assert(offsetof(native_ros_sync_task,wait_flags)==64,"ROS wait flags");
_Static_assert(offsetof(native_ros_sync_task,saved_psr)==68,"ROS PSR");
_Static_assert(sizeof(native_ros_semaphore)==12,"ROS semaphore ABI");
extern volatile native_ros_sync_task * volatile native_ros_current_task;
extern volatile native_ros_link native_ros_ready_queues[],native_ros_timer_queue;
extern volatile native_u16 native_ros_tick_epoch;
extern volatile native_u32 native_ros_tick;
extern volatile native_ros_semaphore *const native_ros_semaphore_signal_root;
extern volatile native_ros_semaphore *const native_ros_semaphore_wait_root;
extern volatile native_ros_semaphore native_ros_semaphores[];
native_ros_link *native_ros_queue_move(native_ros_link*,native_ros_link*);
native_ros_link *native_ros_queue_remove(native_ros_link*);
native_ros_link *native_ros_timer_insert(native_ros_link*);
int native_ros_sig_sem(int);
int native_ros_twai_sem(int,int);
int native_ros_schedule(void);
#endif
