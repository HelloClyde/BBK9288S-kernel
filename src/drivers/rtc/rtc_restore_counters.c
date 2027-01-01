/* SPDX-License-Identifier: Apache-2.0
 * Recovery path of the stock RTC handler when neither pending bit is set. */
#include "native_board_registers.h"
#include "rtc_driver_abi.h"
#include "physical_read_cpu.h"

/* The RTC failure path saves two byte arrays separated by an unowned
 * five-byte interval. The counters start at an odd address. Each access is
 * volatile and one byte wide, including both bytes of the day counter. */
struct native_rtc_counter_bytes {
    unsigned char minute, hour, day_lo, day_hi;
};
struct native_rtc_alarm_bytes {
    unsigned char minute, hour, control;
};
__attribute__((used,aligned(1),section(".bss.native_rtc_counter_shadow")))
volatile struct native_rtc_counter_bytes native_rtc_counter_shadow;
__attribute__((used,aligned(1),section(".bss.native_rtc_alarm_shadow")))
volatile struct native_rtc_alarm_bytes native_rtc_alarm_shadow;
_Static_assert(sizeof(native_rtc_counter_shadow)==4 &&
               __builtin_offsetof(struct native_rtc_counter_bytes,hour)==1 &&
               __builtin_offsetof(struct native_rtc_counter_bytes,day_lo)==2 &&
               __builtin_offsetof(struct native_rtc_counter_bytes,day_hi)==3,
               "RTC counter shadow offsets");
_Static_assert(sizeof(native_rtc_alarm_shadow)==3 &&
               __builtin_offsetof(struct native_rtc_alarm_bytes,hour)==1 &&
               __builtin_offsetof(struct native_rtc_alarm_bytes,control)==2,
               "RTC alarm shadow offsets");
RTC_FN(native_rtc_RestoreCounters)
void native_rtc_RestoreCounters(void)
{
    C33_RTC.counter_control=0;
    /* Save each byte immediately. The original reuses the local copies
     * of the four active counters rather than reading back the shadows. */
    unsigned char minute=C33_RTC.minute;
    native_rtc_counter_shadow.minute=minute;
    unsigned char hour=C33_RTC.hour;
    native_rtc_counter_shadow.hour=hour;
    unsigned char day_lo=C33_RTC.day_lo;
    native_rtc_counter_shadow.day_lo=day_lo;
    unsigned char day_hi=C33_RTC.day_hi;
    native_rtc_counter_shadow.day_hi=day_hi;
    native_rtc_alarm_shadow.minute=C33_RTC.alarm_minute;
    native_rtc_alarm_shadow.hour=C33_RTC.alarm_hour;
    native_rtc_alarm_shadow.control=C33_RTC.control;

    C33_RTC.counter_control=2;
    C33_RTC.minute=minute;
    C33_RTC.hour=hour;
    C33_RTC.day_lo=day_lo;
    C33_RTC.day_hi=day_hi;
    C33_RTC.alarm_minute=0;
    C33_RTC.alarm_hour=0;
    C33_RTC.control=0;

    C33_RTC.alarm_control|=0xe3u;
    physical_atomic_set(C33_REG_ADDR(C33_RTC.alarm_control),4);
    physical_atomic_set(C33_REG_ADDR(C33_RTC.alarm_control),2);
    physical_atomic_set(C33_REG_ADDR(C33_RTC.alarm_control),3);
    physical_atomic_clear(C33_REG_ADDR(C33_RTC.alarm_control),4);
    C33_RTC.alarm_control|=3u;
    C33_INTERRUPT.priority[11]=5;
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[7]),1);
    C33_RTC.counter_control=1;
}
