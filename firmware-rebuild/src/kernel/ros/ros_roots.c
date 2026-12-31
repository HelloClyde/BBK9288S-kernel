/* SPDX-License-Identifier: Apache-2.0
 * Each service has a fixed ROM slot. IDs start at one. Express the ROM bias
 * in address units, without forming an out-of-bounds C array subscript. */
#include "native_ros_registry.h"
#define SLOT(n) __attribute__((used,aligned(4),section(".ros_root." #n)))
#define ROOT(n,bank) SLOT(n) __typeof__(native_ros_##bank[0]) *const native_ros_##n##_root = \
    (__typeof__(native_ros_##bank[0]) *) ((native_addr32)native_ros_##bank - sizeof(native_ros_##bank[0]));
#define CLOCK_SLOT() \
    SLOT(tick_step) const volatile native_u16 native_ros_tick_step=1; \
    __attribute__((used,aligned(2),section(".ros_tick_padding"))) const native_u16 native_ros_tick_padding=0;
NATIVE_ROS_REGISTRY(ROOT,CLOCK_SLOT)
#undef CLOCK_SLOT
#undef ROOT
#undef SLOT
