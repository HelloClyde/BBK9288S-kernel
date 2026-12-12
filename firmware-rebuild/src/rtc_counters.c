/* SPDX-License-Identifier: Apache-2.0 */
#include "rtc_driver_abi.h"
RTC_FN(native_rtc_ReadCounters)
void native_rtc_ReadCounters(volatile unsigned char *second,volatile unsigned char *minute,volatile unsigned char *hour,volatile unsigned short *days)
{
    unsigned first_second,first_minute,first_hour,first_low,first_high;
    unsigned retry=0;
    for(;;){
        first_second=RTC_B(RTC_SECOND);first_minute=RTC_B(RTC_MINUTE);first_hour=RTC_B(RTC_HOUR);
        first_low=RTC_B(RTC_DAY_LO);first_high=RTC_B(RTC_DAY_HI);
        unsigned second_second=RTC_B(RTC_SECOND),second_minute=RTC_B(RTC_MINUTE),second_hour=RTC_B(RTC_HOUR);
        unsigned second_low=RTC_B(RTC_DAY_LO),second_high=RTC_B(RTC_DAY_HI);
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
    RTC_B(RTC_COUNTER_CONTROL)=0;
    RTC_B(RTC_ITC_ENABLE)&=(unsigned char)~2u;
    RTC_B(RTC_COUNTER_CONTROL)=2;
    RTC_B(RTC_MINUTE)=(unsigned char)minute;RTC_B(RTC_HOUR)=(unsigned char)hour;
    RTC_B(RTC_DAY_LO)=(unsigned char)days;RTC_B(RTC_DAY_HI)=(unsigned char)(days>>8);
    RTC_B(RTC_COUNTER_CONTROL)=1;
}
RTC_FN(native_rtc_ClearAlarmIRQ)
void native_rtc_ClearAlarmIRQ(void){RTC_B(RTC_ITC_ENABLE)&=(unsigned char)~2u;}
RTC_FN(native_rtc_EnableAlarmIRQ)
void native_rtc_EnableAlarmIRQ(void){RTC_B(RTC_ITC_ENABLE)|=2;}
RTC_FN(native_rtc_DisableAlarmTime)
void native_rtc_DisableAlarmTime(void){RTC_B(RTC_ALARM_USER_GATE)=0;}
RTC_FN(native_rtc_EnableAlarmTime)
void native_rtc_EnableAlarmTime(void){RTC_B(RTC_ALARM_USER_GATE)=1;}
