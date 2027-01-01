/* SPDX-License-Identifier: Apache-2.0
 * Factory ROS queue/semaphore ABI, recovered from the pinned 20060802 image.
 * Only verified fields are named. Scheduling/context frames remain separate.
 */
#ifndef NATIVE_ROS_SYNC_H
#define NATIVE_ROS_SYNC_H
#include "native_subsystems.h"
#include "native_ros_state.h"
#include "native_ros_semaphore.h"
typedef struct native_ros_link {
    struct native_ros_link *next,*previous;
} native_ros_link;
typedef struct {
    native_ros_link ready_or_wait,timer;
    native_addr32 saved_sp;
    native_addr32 stack_top;
    native_addr32 entry;
    /* The scheduler leaves these service-owned words live while blocked.
     * The message cursor advances once per transferred byte. The following
     * word is a byte count for senders and an output pointer for receivers. */
    volatile native_u32 *flag_output;
    volatile native_addr32 *mail_output;
    native_addr32 message_cursor;
    union {
        native_u32 send_size;
        volatile native_u32 *receive_size;
    };
    volatile native_addr32 *pool_output;
    native_u32 pool_size;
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
_Static_assert(offsetof(native_ros_sync_task,flag_output)==28,"ROS task flag_output");
_Static_assert(offsetof(native_ros_sync_task,mail_output)==32,"ROS task mail_output");
_Static_assert(offsetof(native_ros_sync_task,message_cursor)==36,"ROS task message_cursor");
_Static_assert(offsetof(native_ros_sync_task,send_size)==40,"ROS task send_size");
_Static_assert(offsetof(native_ros_sync_task,receive_size)==40,"ROS task receive_size");
_Static_assert(offsetof(native_ros_sync_task,pool_output)==44,"ROS task pool_output");
_Static_assert(offsetof(native_ros_sync_task,pool_size)==48,"ROS task pool_size");
_Static_assert(offsetof(native_ros_sync_task,deadline)==52,"ROS deadline");
_Static_assert(offsetof(native_ros_sync_task,epoch)==56,"ROS epoch");
_Static_assert(offsetof(native_ros_sync_task,wake_count)==58,"ROS wake counter");
_Static_assert(offsetof(native_ros_sync_task,priority)==60,"ROS priority");
_Static_assert(offsetof(native_ros_sync_task,initial_priority)==61,"ROS initial priority");
_Static_assert(offsetof(native_ros_sync_task,priority_and_state)==60,"ROS native state word");
_Static_assert(offsetof(native_ros_sync_task,state)==63,"ROS state");
_Static_assert(offsetof(native_ros_sync_task,wait_flags)==64,"ROS wait flags");
_Static_assert(offsetof(native_ros_sync_task,saved_psr)==68,"ROS PSR");
_Static_assert(sizeof(native_ros_semaphore)==12 &&
               offsetof(native_ros_semaphore,maximum)==8 &&
               offsetof(native_ros_semaphore,count)==9,"ROS semaphore ABI");
/* Voluntary calls return through R4, popn R3, then RETI.
 * Hardware interrupts use another stack. A suspended task can only have
 * its result written when the surrounding service permits a wakeup. */
typedef struct {
    native_u32 result, registers[4], psr;
    native_addr32 pc;
} native_ros_wait_frame;
_Static_assert(offsetof(native_ros_wait_frame,result)==0 && offsetof(native_ros_wait_frame,registers)==4,"voluntary result");
_Static_assert(offsetof(native_ros_wait_frame,psr)==20 && offsetof(native_ros_wait_frame,pc)==24,"voluntary return");
_Static_assert(sizeof(native_ros_wait_frame)==28,"voluntary save area");
_Static_assert(offsetof(native_ros_sync_task,timer)==8,"task timer link");
static __attribute__((always_inline)) inline void
native_ros_write_wait_result(volatile native_ros_sync_task *task,native_u32 result)
{
    volatile native_ros_wait_frame *frame=(void *)task->saved_sp;
    frame->result=result;
}
static __attribute__((always_inline)) inline volatile native_ros_sync_task *
native_ros_task_from_timer(native_ros_link *link)
{
    return (void *)((native_u8 *)link - offsetof(native_ros_sync_task,timer));
}
extern volatile native_ros_sync_task * volatile native_ros_current_task;
extern volatile native_ros_link native_ros_ready_queues[],native_ros_timer_queue;
extern volatile native_u16 native_ros_tick_epoch;
extern volatile native_u32 native_ros_tick;
extern volatile native_ros_semaphore native_ros_semaphores[];
native_ros_link *native_ros_queue_move(native_ros_link*,native_ros_link*);
native_ros_link *native_ros_queue_remove(native_ros_link*);
native_ros_link *native_ros_timer_insert(native_ros_link*);
int native_ros_schedule(void);
#endif
