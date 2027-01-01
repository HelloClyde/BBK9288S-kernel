/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_RTC_DRIVER_ABI_H
#define NATIVE_RTC_DRIVER_ABI_H
/* Reuse the frozen Time40 aliases: actual C consumers must have precisely
 * the same types, not another record guessed from a matching sizeof. */
#include "native_clock_display.h"
#include "native_boot_io.h"
#include "native_board_registers.h"
#include "time_settings_abi.h"
#define RTC_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define RTC_B(a) (*(volatile unsigned char*)(unsigned)(a))
#define RTC_ALARM_USER_GATE BBK_IO_BOARD_ENABLED
#define RTC_MATCHED_ALARM_FLAG BBK_IO_BOARD_ALARM_MATCH
#define RTC_SUPPRESS_IRQ_FLAG BBK_IO_BOARD_SUPPRESS_RTC_IRQ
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
    return *(const volatile unsigned short*)(BBK_CLOCK_ADDR(month_lengths)+sizeof(unsigned short)*(leap*13u+month));
}
void native_rtc_ReadCounters(volatile unsigned char*,volatile unsigned char*,volatile unsigned char*,volatile unsigned short*);
void native_rtc_WriteCounters(unsigned,unsigned,unsigned,unsigned);
unsigned native_rtc_IsLeapYear(unsigned);
unsigned native_rtc_DaysFrom1601(unsigned,unsigned,unsigned);
unsigned char native_rtc_GetWeek(void);
unsigned native_rtc_WeekForDate(unsigned,unsigned,unsigned);
void native_rtc_DateFromCounter(unsigned,volatile unsigned char*,volatile unsigned char*,volatile unsigned short*);
void native_rtc_SetAlarmTime(time_settings_rtc_time);
void native_rtc_ClearAlarmIRQ(void);
void native_rtc_EnableAlarmIRQ(void);
void native_rtc_DisableAlarmTime(void);
void native_rtc_EnableAlarmTime(void);
void native_rtc_ArmNextMinute(void);
/* Existing FS consumer contract, explicit ordinary C address conversion. */
#include "native_rtc_calendar_words.h"
#endif
