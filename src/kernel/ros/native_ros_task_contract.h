/* SPDX-License-Identifier: Apache-2.0
 * ROS cold startup, task control and time services. Keep public IDs and
 * priorities one-based. A signed ID check must precede any root lookup.
 */
#ifndef NATIVE_ROS_TASK_CONTRACT_H
#define NATIVE_ROS_TASK_CONTRACT_H
#include "native_ros_registry.h"
#include "native_cpu_ie.h"

#define ROS_ELEMENT_COUNT(a) (sizeof(a) / sizeof((a)[0]))
enum {
    ROS_TASK_LIMIT = ROS_ELEMENT_COUNT(native_ros_first_task),
    ROS_FIRST_PRIORITY = 1,
    ROS_PRIORITY_COUNT = ROS_ELEMENT_COUNT(native_ros_ready_queues)
};
_Static_assert(ROS_TASK_LIMIT == 8 && ROS_PRIORITY_COUNT == 8,
               "stock task and priority bank extents");
_Static_assert(offsetof(native_ros_sync_task,ready_or_wait) == 0 &&
               offsetof(native_ros_sync_task,timer) == sizeof(native_ros_link),
               "two distinct links per task");

/* The word following the ready rings is a separate linker object.
 * Startup writes a signed int. The scheduler scans C33 address words. */
extern volatile int native_ros_ready_sentinel;
enum { ROS_READY_STOP = -1 };
_Static_assert((native_addr32)ROS_READY_STOP == ~0u, "ready scan stop word");

/* Signed service result and timeout constants from ros33/itron.h.
 * E_RLWAI goes to the saved R4 word. TMO_FEVR skips timer insertion. */
enum {
    ROS_E_PAR = -33, ROS_E_ID = -35, ROS_E_NOEXS = -52, ROS_E_OBJ = -63,
    ROS_E_CTX = -69, ROS_E_QOVR = -73, ROS_E_TMOUT = -85, ROS_E_RLWAI = -86,
    ROS_TMO_POL = 0, ROS_TMO_FEVR = -1
};

/* Reset a queue sentinel or a detached task node. Both pointers point to
 * the node itself. Store the forward link first, as the firmware does. */
static __attribute__((always_inline)) inline void
native_ros_link_init(volatile native_ros_link *node)
{
    node->next = (native_ros_link *)node;
    node->previous = (native_ros_link *)node;
}
#endif
