/* SPDX-License-Identifier: Apache-2.0
 * Convert a ROS task or its leading wait node to the firmware's 1-based ID.
 * The caller handles the empty list sentinel before this conversion.
 */
#ifndef NATIVE_ROS_TASK_NUMBER_H
#define NATIVE_ROS_TASK_NUMBER_H

#include "native_ros_objects.h"
_Static_assert(offsetof(native_ros_sync_task,ready_or_wait)==0,
               "ROS wait node must begin its task record");
_Static_assert(sizeof(native_ros_sync_task)==9u*8u,
               "ROS task record stride");

/* Keep the low product and the signed right shift on C33. Integer division
 * changes results for out-of-table or unaligned values that can reach these
 * services. This arithmetic does not dereference a waiter. */
static __attribute__((always_inline)) inline unsigned
native_ros_task_number(const volatile void *record)
{
    native_addr32 delta=(native_addr32)record-(native_addr32)&native_ros_first_task[0];
    unsigned low_product=delta*0x38e38e39u;
    return (unsigned)(((int)low_product>>3)+1);
}
#endif
