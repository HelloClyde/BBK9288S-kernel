/* SPDX-License-Identifier: Apache-2.0 */
#include "rtc_driver_abi.h"
RTC_FN(native_rtc_IsLeapYear)
unsigned native_rtc_IsLeapYear(unsigned raw_year)
{
    unsigned year=(unsigned short)raw_year;
    if(year&3u)return 0;
    if((unsigned short)rtc_u_rem(year,100))return 1;
    return (unsigned short)rtc_u_rem(year,400)==0;
}
RTC_FN(native_rtc_DaysFrom1601)
unsigned native_rtc_DaysFrom1601(unsigned raw_year,unsigned raw_month,unsigned raw_day)
{
    unsigned year=(unsigned short)raw_year,month=(unsigned short)raw_month,day=(unsigned short)raw_day;
    unsigned delta=(unsigned short)(year-1601u);
    unsigned result=delta*365u+(delta>>2);
    result-=(unsigned short)rtc_u_div(delta,100);
    result+=(unsigned short)rtc_u_div(delta,400);
    unsigned leap=native_rtc_IsLeapYear(year);
    for(unsigned i=1;i<month;++i)result+=rtc_month_days(leap,i);
    return result+(unsigned short)(day-1u);
}
RTC_FN(native_rtc_GetWeek)
unsigned char native_rtc_GetWeek(void)
{
    unsigned low=RTC_B(RTC_DAY_LO),high=RTC_B(RTC_DAY_HI);
    return (unsigned char)rtc_s_rem((low|(high<<8))+1u,7);
}
RTC_FN(native_rtc_WeekForDate)
unsigned native_rtc_WeekForDate(unsigned raw_year,unsigned raw_month,unsigned raw_day)
{
    unsigned year=(unsigned short)raw_year,month=(unsigned short)raw_month,day=(unsigned short)raw_day;
    if(year-1901u>149u || month-1u>11u || !day)return 0;
    unsigned leap=native_rtc_IsLeapYear(year);
    if(day>rtc_month_days(leap,month))return 0;
    return rtc_u_rem(native_rtc_DaysFrom1601(year,month,day),7);
}
RTC_FN(native_rtc_DateFromCounter)
void native_rtc_DateFromCounter(unsigned raw_days,volatile unsigned char *day,volatile unsigned char *month,volatile unsigned short *year)
{
    unsigned total=(unsigned short)raw_days+RTC_EPOCH_OFFSET;
    *year=2049;*month=12;*day=31;
    unsigned candidate=(unsigned short)(rtc_s_div(total,366)+1601u);
    while(candidate<=2050u){
        unsigned beginning=native_rtc_DaysFrom1601(candidate,1,1);
        if(beginning==total){*year=(unsigned short)candidate;*month=1;*day=1;return;}
        if((int)beginning>(int)total){
            candidate=(unsigned short)(candidate-1u);*year=(unsigned short)candidate;
            int remaining=(int)(total-native_rtc_DaysFrom1601(candidate,1,1));
            unsigned leap=native_rtc_IsLeapYear(candidate),m=1;
            while(m<=12u){remaining-=(int)rtc_month_days(leap,m);if(remaining<0)break;++m;}
            *month=(unsigned char)m;*day=(unsigned char)(remaining+(int)rtc_month_days(leap,m)+1);return;
        }
        candidate=(unsigned short)(candidate+1u);
    }
}
