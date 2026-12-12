/* SPDX-License-Identifier: Apache-2.0 */
#include "time_settings_abi.h"
TS_FN(native_time_IsLeapYear)
int native_time_IsLeapYear(int year)
{
    if(!ts_rem(year,400))return 1;
    if((unsigned)year&3u)return 0;
    return ts_rem(year,100)!=0;
}
TS_FN(native_time_DaysInMonth)
int native_time_DaysInMonth(int year,int month)
{
    if(month==2)return 28+native_time_IsLeapYear(year);
    if(month<=7)return 30+((unsigned)month&1u);
    return 30+!((unsigned)month&1u);
}
