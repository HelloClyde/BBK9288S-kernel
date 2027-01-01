/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_TIME_SETTINGS_RTC_TYPES_H
#define NATIVE_TIME_SETTINGS_RTC_TYPES_H
#include <stddef.h>
typedef struct {unsigned char hour,minute,second,attr;unsigned short millsec,dayfrom1900;} time_settings_rtc_time;
typedef struct {unsigned short year;unsigned char month,day,week,reserved;} time_settings_rtc_date;
_Static_assert(sizeof(time_settings_rtc_time)==8 && offsetof(time_settings_rtc_time,millsec)==4,"SDK TimeInfo");
_Static_assert(sizeof(time_settings_rtc_date)==6 && offsetof(time_settings_rtc_date,day)==3,"SDK DateInfo");
#endif
