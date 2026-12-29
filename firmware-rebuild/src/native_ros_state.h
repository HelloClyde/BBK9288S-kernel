/* SPDX-License-Identifier: Apache-2.0
 * ROS task flags in the 72-byte task record. A task can be waiting
 * and suspended at once. Keeping the two state bits separate matters
 * when a timeout fires while a task is suspended.
 */
#ifndef NATIVE_ROS_STATE_H
#define NATIVE_ROS_STATE_H

/* State is byte 63; the query service returns that same byte. */
enum {
    ROS_TASK_ACTIVE = 1u,
    ROS_TASK_SAVED = 2u,
    ROS_TASK_READY = ROS_TASK_ACTIVE | ROS_TASK_SAVED,
    ROS_TASK_WAITING = 4u,
    ROS_TASK_SUSPENDED = 8u,
    ROS_TASK_DORMANT = 16u,
    ROS_FULL_CONTEXT = 1u
};

/* wait_flags is a 16-bit field. Preserve the individual read/modify/write
 * operations, including the clock's equality test for an ordinary delay. */
enum {
    ROS_WAIT_SLEEP = 1u,
    ROS_WAIT_DELAY = 2u,
    ROS_WAIT_EVENT = 0x10u,
    ROS_WAIT_SEMAPHORE = 0x20u,
    ROS_WAIT_MAILBOX = 0x40u,
    ROS_WAIT_SEND_BUFFER = 0x80u,
    ROS_WAIT_RECEIVE_BUFFER = 0x100u,
    ROS_WAIT_VARIABLE_POOL = 0x200u,
    ROS_WAIT_FIXED_POOL = 0x400u
};

/* loc_cpu sets the dispatch inhibit and CPU lock bits together.
 * The pending request resides in a different byte. */
enum {
    ROS_DISPATCH_DISABLED = 1u,
    ROS_CPU_LOCK = 2u,
    ROS_CPU_LOCKED = ROS_DISPATCH_DISABLED | ROS_CPU_LOCK,
    ROS_IN_INTERRUPT = 4u,
    ROS_DEFER_DISPATCH = ROS_CPU_LOCKED | ROS_IN_INTERRUPT,
    ROS_RESCHEDULE = 1u
};

#define ROS_PACK_STATE(value) ((unsigned)(value) << 24)
_Static_assert(ROS_PACK_STATE(ROS_TASK_DORMANT | ROS_TASK_SUSPENDED)==0x18000000u,
               "packed task status mask");
_Static_assert(ROS_TASK_READY==3u && ROS_CPU_LOCKED==3u && ROS_DEFER_DISPATCH==7u,
               "ROS scheduler contract");
_Static_assert((ROS_WAIT_SLEEP | ROS_WAIT_DELAY | ROS_WAIT_EVENT |
                ROS_WAIT_SEMAPHORE | ROS_WAIT_MAILBOX | ROS_WAIT_SEND_BUFFER |
                ROS_WAIT_RECEIVE_BUFFER | ROS_WAIT_VARIABLE_POOL |
                ROS_WAIT_FIXED_POOL)==0x7f3u, "wait reasons");
#endif
