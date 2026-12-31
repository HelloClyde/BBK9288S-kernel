/* SPDX-License-Identifier: Apache-2.0
 * C33 retained RAM at the top of internal memory.  The stock code checks
 * boot_marker and the four signature bytes before deciding what to reset.
 * This is an address view only. Never allocate, copy or zero the complete
 * block during startup. Power loss is allowed to invalidate these fields.
 */
#ifndef NATIVE_RETAINED_RAM_H
#define NATIVE_RETAINED_RAM_H
#include "time_settings_rtc_types.h"

struct BbkRetainedState {
    union {
        time_settings_rtc_time time;
        unsigned short hour_minute;
    } alarm;
    unsigned char wake_reason, alarm_pending, dictionary_installed, reserved_0b;
    unsigned short touch_origin_x, touch_origin_y;
    unsigned touch_scale_x_bits, touch_scale_y_bits;
    union {
        unsigned mode;
        unsigned char low;
    } ime;
    unsigned char restart_flag, clock_format, reserved_1e[20];
    unsigned char battery_thresholds[4], backlight_calibration, reserved_37[4], boot_marker;
    unsigned char signature[4];
};
#define BBK_RETAINED_BASE 0x3fc0u
#define BBK_RETAINED (*(volatile struct BbkRetainedState *)BBK_RETAINED_BASE)
#define BBK_RETAINED_ADDR(field) (BBK_RETAINED_BASE+__builtin_offsetof(struct BbkRetainedState,field))
_Static_assert(sizeof(struct BbkRetainedState)==64 &&
               BBK_RETAINED_ADDR(alarm.time.hour)==0x3fc0u &&
               BBK_RETAINED_ADDR(alarm.time.minute)==0x3fc1u &&
               BBK_RETAINED_ADDR(alarm.time.attr)==0x3fc3u &&
               BBK_RETAINED_ADDR(alarm.time.dayfrom1900)==0x3fc6u &&
               BBK_RETAINED_ADDR(alarm.hour_minute)==0x3fc0u,"retained RTC alarm");
_Static_assert(BBK_RETAINED_ADDR(wake_reason)==0x3fc8u &&
               BBK_RETAINED_ADDR(alarm_pending)==0x3fc9u &&
               BBK_RETAINED_ADDR(dictionary_installed)==0x3fcau,"retained IRQ state");
_Static_assert(BBK_RETAINED_ADDR(touch_origin_x)==0x3fccu &&
               BBK_RETAINED_ADDR(touch_origin_y)==0x3fceu &&
               BBK_RETAINED_ADDR(touch_scale_x_bits)==0x3fd0u &&
               BBK_RETAINED_ADDR(touch_scale_y_bits)==0x3fd4u,"retained calibration");
_Static_assert(BBK_RETAINED_ADDR(ime.mode)==0x3fd8u &&
               BBK_RETAINED_ADDR(ime.low)==0x3fd8u &&
               BBK_RETAINED_ADDR(restart_flag)==0x3fdcu &&
               BBK_RETAINED_ADDR(clock_format)==0x3fddu,"retained preferences");
_Static_assert(BBK_RETAINED_ADDR(battery_thresholds[0])==0x3ff2u &&
               BBK_RETAINED_ADDR(battery_thresholds[3])==0x3ff5u &&
               BBK_RETAINED_ADDR(backlight_calibration)==0x3ff6u &&
               BBK_RETAINED_ADDR(boot_marker)==0x3ffbu &&
               BBK_RETAINED_ADDR(signature)==0x3ffcu &&
               BBK_RETAINED_ADDR(signature[3])==0x3fffu,"retained boot fields");
#endif
