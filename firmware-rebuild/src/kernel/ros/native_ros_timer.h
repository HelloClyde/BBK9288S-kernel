/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_ROS_TIMER_H
#define NATIVE_ROS_TIMER_H
#include "native_ros_irq.h"
#include "native_ros_service.h"

/* C33 SDK ros33/itron.h. HNDR_CYC and HNDR_ALM describe the
 * callback in byte 34. TCY_INI and TTM_REL are separate arguments. */
enum {
    ROS_HNDR_NONE=0, ROS_HNDR_CYC=1, ROS_HNDR_ALM=2,
    ROS_TCY_OFF=0, ROS_TCY_ON=1, ROS_TCY_INI=2,
    ROS_TTM_ABS=0, ROS_TTM_REL=1,
    ROS_CYCHNDR_NUM=8, ROS_ALMHNDR_NUM=8,
    ROS_TIMER_E_PAR=-33, ROS_TIMER_E_NOEXS=-52
};
#define ROS_TIMER_NADR ((native_addr32)-1)

/* These fields report the ROS implementation to BDA programs. They are
 * unrelated to the launcher release string or to the device model. */
typedef struct native_ros_version {
    native_u16 maker, id, spver, prver;
    native_u16 prno[4];
    native_u16 cpu, var;
} timer_version;
_Static_assert(sizeof(timer_version)==20 && offsetof(timer_version,id)==2 &&
    offsetof(timer_version,spver)==4 && offsetof(timer_version,prver)==6 &&
    offsetof(timer_version,prno)==8 && offsetof(timer_version,cpu)==16 &&
    offsetof(timer_version,var)==18,"ROS T_VER");

typedef struct { native_ros_time left; native_u32 enabled; } timer_cyclic_status;
_Static_assert(sizeof(timer_cyclic_status)==12 &&
    offsetof(timer_cyclic_status,enabled)==8,"ROS cyclic query ABI");
_Static_assert(offsetof(native_ros_callback,enabled)==12 &&
    offsetof(native_ros_callback,mode)==16,"ROS callback options");
#endif
