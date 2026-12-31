/* SPDX-License-Identifier: Apache-2.0
 * Two adjacent ROM ranges are copied into disjoint internal RAM regions.
 * The structures describe placement only. Executable members denote raw
 * destination extents, never extra definitions of the executable code.
 */
#ifndef NATIVE_IRAM_STAGES_H
#define NATIVE_IRAM_STAGES_H
#include <stddef.h>
struct WakeState {
    unsigned char reserved_1400;
    unsigned char minute, hour, day_low, day_high;
    unsigned char reserved_1405[5];
    unsigned char alarm_minute, alarm_hour, control;
    unsigned char reserved_140d[3];
    unsigned key_wait_counter;
};
struct BbkWakeStage {
    struct WakeState state;
    unsigned char irqs_and_delays[368];
    unsigned char power_service[2962];
    unsigned char trailing[46];
};
struct BbkBootStage {
    unsigned char idle_counter[sizeof(unsigned)];
    unsigned char idle_service[96];
    unsigned char rotation_service[218];
    unsigned char reserved[16];
};
enum {
    BBK_WAKE_LOAD=0x02000e54u,
    BBK_WAKE_RUN=0x1400u,
    BBK_WAKE_END=BBK_WAKE_RUN+sizeof(struct BbkWakeStage),
    BBK_BOOT_LOAD=BBK_WAKE_LOAD+sizeof(struct BbkWakeStage),
    BBK_BOOT_RUN=0x10u,
    BBK_BOOT_LENGTH=sizeof(struct BbkBootStage)
};
#define BBK_WAKE_STATE (*(volatile struct WakeState *)BBK_WAKE_RUN)
_Static_assert(sizeof(struct WakeState)==20 && offsetof(struct WakeState,minute)==1 &&
               offsetof(struct WakeState,day_high)==4 && offsetof(struct WakeState,alarm_minute)==10 &&
               offsetof(struct WakeState,control)==12 && offsetof(struct WakeState,key_wait_counter)==16,
               "RTC snapshots and key release countdown");
_Static_assert(BBK_WAKE_RUN+offsetof(struct BbkWakeStage,irqs_and_delays)==0x1414 &&
               BBK_WAKE_RUN+offsetof(struct BbkWakeStage,power_service)==0x1584 &&
               BBK_WAKE_RUN+offsetof(struct BbkWakeStage,trailing)==0x2116 &&
               BBK_WAKE_END==0x2144 && sizeof(struct BbkWakeStage)==849*sizeof(unsigned),
               "wake overlay layout");
_Static_assert(BBK_BOOT_LOAD==0x02001b98 && BBK_BOOT_LOAD+BBK_BOOT_LENGTH==0x02001ce6 &&
               BBK_BOOT_RUN+offsetof(struct BbkBootStage,idle_service)==0x14 &&
               BBK_BOOT_RUN+offsetof(struct BbkBootStage,rotation_service)==0x74 &&
               BBK_BOOT_RUN+offsetof(struct BbkBootStage,reserved)==0x14e &&
               BBK_BOOT_LENGTH==334,"reset overlay layout");
#endif
