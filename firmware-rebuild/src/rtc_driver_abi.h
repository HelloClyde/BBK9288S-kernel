/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_RTC_DRIVER_ABI_H
#define NATIVE_RTC_DRIVER_ABI_H
/* Reuse the frozen Time40 aliases: actual C consumers must have precisely
 * the same types, not another record guessed from a matching sizeof. */
#include "time_settings_abi.h"
#define RTC_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define RTC_B(a) (*(volatile unsigned char*)(unsigned)(a))
#define RTC_COUNTER_CONTROL 0x40151u
#define RTC_ALARM_CONTROL 0x40152u
#define RTC_SECOND 0x40154u
#define RTC_MINUTE 0x40155u
#define RTC_HOUR 0x40156u
#define RTC_DAY_LO 0x40157u
#define RTC_DAY_HI 0x40158u
#define RTC_ALARM_MINUTE 0x40159u
#define RTC_ALARM_HOUR 0x4015au
#define RTC_ITC_ENABLE 0x40277u
#define RTC_ITC_PENDING 0x40287u
#define RTC_ALARM_USER_GATE 0x2380000u
#define RTC_MATCHED_ALARM_FLAG 0x238000au
#define RTC_SUPPRESS_IRQ_FLAG 0x238000du
#define RTC_EPOCH_OFFSET 109572u
#define RTC_LAST_VALID_DAY 54421u
static inline unsigned rtc_u_div(unsigned a,unsigned b){return native_runtime_signed_divide(a,b);}
static inline unsigned rtc_u_rem(unsigned a,unsigned b){return native_runtime_unsigned_remainder(a,b);}
static inline unsigned rtc_s_div(unsigned a,unsigned b){return native_runtime_map_divide(a,b);}
static inline unsigned rtc_s_rem(unsigned a,unsigned b){return native_runtime_signed_remainder(a,b);}
static inline unsigned rtc_month_days(unsigned leap,unsigned month)
{
    /* This is the actual flat ROM view. Unvalidated raw month widths in the
     * low-level day encoder retain their original physical reads. */
    return *(const volatile unsigned short*)(0x2099018u+2u*(leap*13u+month));
}
void native_rtc_ReadCounters(volatile unsigned char*,volatile unsigned char*,volatile unsigned char*,volatile unsigned short*);
void native_rtc_WriteCounters(unsigned,unsigned,unsigned,unsigned);
unsigned native_rtc_IsLeapYear(unsigned);
unsigned native_rtc_DaysFrom1601(unsigned,unsigned,unsigned);
unsigned char native_rtc_GetWeek(void);
unsigned native_rtc_WeekForDate(unsigned,unsigned,unsigned);
void native_rtc_DateFromCounter(unsigned,volatile unsigned char*,volatile unsigned char*,volatile unsigned short*);
void native_rtc_SetCurrDateTime(time_settings_rtc_time,time_settings_rtc_date);
void native_rtc_GetCurrDateTime(time_settings_rtc_time*,time_settings_rtc_date*);
void native_rtc_SetAlarmTime(time_settings_rtc_time);
void native_rtc_ClearAlarmIRQ(void);
void native_rtc_EnableAlarmIRQ(void);
void native_rtc_DisableAlarmTime(void);
void native_rtc_EnableAlarmTime(void);
void native_rtc_ArmNextMinute(void);
/* Existing FS consumer contract, explicit ordinary C address conversion. */
void native_rtc_read_calendar_words(unsigned,unsigned);
#endif
