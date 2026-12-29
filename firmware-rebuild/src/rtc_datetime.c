/* SPDX-License-Identifier: Apache-2.0 */
#include "rtc_driver_abi.h"
RTC_FN(native_rtc_SetAlarmTime)
void native_rtc_SetAlarmTime(time_settings_rtc_time alarm)
{
    C33_RTC.counter_control=0;
    C33_INTERRUPT.enable[7]&=(unsigned char)~2u;
    unsigned minute=C33_RTC.minute,hour=C33_RTC.hour;
    if(minute==alarm.minute && hour==alarm.hour)RTC_B(RTC_MATCHED_ALARM_FLAG)=1;
    C33_RTC.alarm_minute=alarm.minute;C33_RTC.alarm_hour=alarm.hour;
    C33_RTC.alarm_control|=3;
    C33_INTERRUPT.flags[7]|=2;
    if(!RTC_B(RTC_SUPPRESS_IRQ_FLAG))C33_INTERRUPT.enable[7]|=2;
    C33_RTC.counter_control|=1;
}
RTC_FN(native_rtc_GetCurrDateTime)
void native_rtc_GetCurrDateTime(time_settings_rtc_time *time_out,time_settings_rtc_date *date_out)
{
    volatile time_settings_rtc_time *time=time_out;
    volatile time_settings_rtc_date *date=date_out;
    unsigned short days;
    native_rtc_ReadCounters(&time->second,&time->minute,&time->hour,&days);
    if(days>RTC_LAST_VALID_DAY || time->second>59 || time->minute>59 || time->hour>23){
        native_rtc_ClearAlarmIRQ();native_rtc_WriteCounters(0,0,0,0);
        /* Only hour/minute are consumed by the private alarm body. Initialize
         * the complete C value instead of copying unwritten private stack. */
        _Alignas(4) time_settings_rtc_time alarm={0,1,0,0,0,0};
        native_rtc_SetAlarmTime(alarm);
        native_rtc_ReadCounters(&time->second,&time->minute,&time->hour,&days);
    }
    native_rtc_DateFromCounter(days,&date->day,&date->month,&date->year);
    date->week=(unsigned char)native_rtc_WeekForDate(date->year,date->month,date->day);
    time->dayfrom1900=days;
}
RTC_FN(native_rtc_SetCurrDateTime)
void native_rtc_SetCurrDateTime(time_settings_rtc_time requested,time_settings_rtc_date date)
{
    _Alignas(4) time_settings_rtc_time current;
    _Alignas(4) time_settings_rtc_date current_date;
    native_rtc_GetCurrDateTime(&current,&current_date);
    if(current.hour==requested.hour && current.minute==requested.minute && current_date.year==date.year &&
        current_date.month==date.month && current_date.day==date.day)return;
    unsigned days=native_rtc_DaysFrom1601(date.year,date.month,date.day)-RTC_EPOCH_OFFSET;
    if(days>RTC_LAST_VALID_DAY)days=0;
    native_rtc_ClearAlarmIRQ();native_rtc_WriteCounters(requested.second,requested.minute,requested.hour,(unsigned short)days);
    native_rtc_ArmNextMinute();
}
RTC_FN(native_rtc_ArmNextMinute)
void native_rtc_ArmNextMinute(void)
{
    _Alignas(4) time_settings_rtc_time time={0,0,0,0,0,0};
    _Alignas(4) time_settings_rtc_date date;
    native_rtc_GetCurrDateTime(&time,&date);
    if(time.minute==59){
        time.minute=0;
        if(time.hour==23){time.hour=0;time.dayfrom1900=(unsigned short)(time.dayfrom1900+1u);}
        else time.hour=(unsigned char)(time.hour+1u);
    }else time.minute=(unsigned char)(time.minute+1u);
    native_rtc_SetAlarmTime(time);
}
__attribute__((used,noinline)) void native_rtc_read_calendar_words(unsigned time,unsigned date)
{native_rtc_GetCurrDateTime((time_settings_rtc_time*)time,(time_settings_rtc_date*)date);}
