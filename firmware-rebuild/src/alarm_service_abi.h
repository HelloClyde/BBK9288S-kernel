/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_ALARM_SERVICE_ABI_H
#define NATIVE_ALARM_SERVICE_ABI_H
struct native_alarm_settings_record;
#include "rtc_driver_abi.h"
#include "fs_read_abi.h"
#include "fs_directory_mutation_abi.h"
#define AL_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define AL_ADDR(p) ((unsigned)(p))
#define AL_PATH ((const char*)0x221ddc4u)
#define AL_MODE_RB ((const char*)0x221dde0u)
#define AL_MODE_WB ((const char*)0x221dddcu)
#define AL_DEFAULT_LABEL ((const char*)0x221dda0u)
#define AL_CURRENT (*(volatile time_settings_rtc_time*)0x3fc0u)
#define AL_FILE_BYTES 1524u

typedef struct native_alarm_settings_record {
    time_settings_rtc_date date;
    time_settings_rtc_time time;
    char label[13];
    char path[200];
    unsigned char reserved227;
} alarm_settings_record;
_Static_assert(sizeof(alarm_settings_record)==228 && offsetof(alarm_settings_record,time)==6 &&
 offsetof(alarm_settings_record,label)==14 && offsetof(alarm_settings_record,path)==27 && offsetof(alarm_settings_record,reserved227)==227,"original file record228");
static inline int al_add(int a,int b){return (int)((unsigned)a+(unsigned)b);}
static inline int al_sub(int a,int b){return (int)((unsigned)a-(unsigned)b);}
static inline int al_mul(int a,int b){return (int)((unsigned)a*(unsigned)b);}
static inline int al_div(int a,int b){return (int)native_runtime_map_divide((unsigned)a,(unsigned)b);}
int native_alarm_DaysFromOrigin(int,int,int);
int native_alarm_ValidDateTime(int,int,int,int,int,int);
int native_alarm_TimeAfter(const volatile time_settings_rtc_time*,const volatile time_settings_rtc_time*);
int native_alarm_WriteDefaults(void);
int native_alarm_OpenSettings(struct u_FAT_FILE**);
int native_alarm_ValidateDailyTime(const volatile time_settings_rtc_time*);
char *native_alarm_CopyDirectoryPrefix(char*,const char*);
char *native_alarm_CopyStem(char*,const char*);
int native_alarm_ValidateRecord(const struct native_alarm_settings_record*);
int native_alarm_GetNewestAlarmInfo(void);
#endif
