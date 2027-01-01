/* SPDX-License-Identifier: Apache-2.0 */
#include "rtc_driver_abi.h"
RTC_FN(native_rtc_ReadCounters)
void native_rtc_ReadCounters(volatile unsigned char *second,volatile unsigned char *minute,volatile unsigned char *hour,volatile unsigned short *days)
{
    unsigned first_second,first_minute,first_hour,first_low,first_high;
    unsigned retry=0;
    for(;;){
        first_second=C33_RTC.second;first_minute=C33_RTC.minute;first_hour=C33_RTC.hour;
        first_low=C33_RTC.day_lo;first_high=C33_RTC.day_hi;
        unsigned second_second=C33_RTC.second,second_minute=C33_RTC.minute,second_hour=C33_RTC.hour;
        unsigned second_low=C33_RTC.day_lo,second_high=C33_RTC.day_hi;
        if(first_second==second_second && first_minute==second_minute && first_hour==second_hour &&
            (first_low|(first_high<<8))==(second_low|(second_high<<8)))break;
        retry=(unsigned char)(retry+1u);if(retry>254u)break;
    }
    *second=(unsigned char)first_second;*minute=(unsigned char)first_minute;*hour=(unsigned char)first_hour;
    *days=(unsigned short)(first_low|(first_high<<8));
}
RTC_FN(native_rtc_WriteCounters)
void native_rtc_WriteCounters(unsigned ignored_second,unsigned raw_minute,unsigned raw_hour,unsigned raw_days)
{
    (void)ignored_second;
    unsigned minute=(unsigned char)raw_minute,hour=(unsigned char)raw_hour,days=(unsigned short)raw_days;
    C33_RTC.counter_control=0;
    C33_INTERRUPT.enable[7]&=(unsigned char)~2u;
    C33_RTC.counter_control=2;
    C33_RTC.minute=(unsigned char)minute;C33_RTC.hour=(unsigned char)hour;
    C33_RTC.day_lo=(unsigned char)days;C33_RTC.day_hi=(unsigned char)(days>>8);
    C33_RTC.counter_control=1;
}
RTC_FN(native_rtc_ClearAlarmIRQ)
void native_rtc_ClearAlarmIRQ(void){C33_INTERRUPT.enable[7]&=(unsigned char)~2u;}
RTC_FN(native_rtc_EnableAlarmIRQ)
void native_rtc_EnableAlarmIRQ(void){C33_INTERRUPT.enable[7]|=2;}
RTC_FN(native_rtc_DisableAlarmTime)
void native_rtc_DisableAlarmTime(void){RTC_B(RTC_ALARM_USER_GATE)=0;}
RTC_FN(native_rtc_EnableAlarmTime)
void native_rtc_EnableAlarmTime(void){RTC_B(RTC_ALARM_USER_GATE)=1;}
