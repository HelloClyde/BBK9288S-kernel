/* SPDX-License-Identifier: Apache-2.0 */
#include "alarm_service_abi.h"
AL_FN(native_alarm_DaysFromOrigin)
int native_alarm_DaysFromOrigin(int year,int month,int day)
{
    int previous=al_sub(year,1);
    int days=al_add(al_mul(previous,365),al_div(previous,4));
    days=al_add(al_sub(days,al_div(previous,100)),al_div(previous,400));
    if(month==1)return al_add(days,day);
    if(month==2)return al_add(al_add(days,31),day);
    days=al_sub(days,7);
    int part=al_add(al_div(al_mul(13,al_add(month,1)),5),al_mul(al_sub(month,1),28));
    part=al_add(al_add(part,day),native_time_IsLeapYear(year));
    return al_add(days,part);
}
AL_FN(native_alarm_ValidDateTime)
int native_alarm_ValidDateTime(int year,int month,int day,int hour,int minute,int second)
{
    if((unsigned)year-1901u>148u || month<=0 || month>12 || day<=0 ||
       day>native_time_DaysInMonth(year,month) || hour<0 || hour>23 || minute<0 || minute>59 || second<0 || second>59)return 0;
    return 1;
}
AL_FN(native_alarm_TimeAfter)
int native_alarm_TimeAfter(const volatile time_settings_rtc_time *a,const volatile time_settings_rtc_time *b)
{
    if(a->dayfrom1900>b->dayfrom1900)return 1;
    if(a->dayfrom1900!=b->dayfrom1900)return 0;
    if(a->hour>b->hour)return 1;
    if(a->hour==b->hour && a->minute>b->minute)return 1;
    if(a->dayfrom1900!=b->dayfrom1900)return 0;
    if(a->hour!=b->hour || a->minute!=b->minute)return 0;
    return a->second>b->second;
}
