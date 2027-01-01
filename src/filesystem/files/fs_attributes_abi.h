/* SPDX-License-Identifier: Apache-2.0 - original FS attribute/query ABI. */
#ifndef PRIVATE_FS_ATTRIBUTES_ABI_H
#define PRIVATE_FS_ATTRIBUTES_ABI_H
#include "native_fs_path_calls.h"
#include "fs_first_abi.h"
struct u_FAT_FILE;
#define FA_H(a) (*(volatile ft_u16*)(ft_u32)(a))
#define FA_W(a) (*(volatile ft_u32*)(ft_u32)(a))
extern volatile int native_fs_path_errno;
extern const volatile ft_u8 native_fs_month_days[12];
#include "native_runtime_bytes.h"
#include "native_rtc_calendar_words.h"
/* Private RTC snapshot, in firmware order. The two calendar buffers use
 * the normal TimeInfo and DateInfo layouts. Preserve the eight-byte date slot. */
#include "time_settings_rtc_types.h"
typedef struct {
    ft_u16 second, minute, hour, day, month, weekday, year;
} fs_calendar_clock;
typedef struct {
    ft_u8 hour, minute, second, attr, timing[4];
} fs_calendar_time_slot;
typedef struct {
    time_settings_rtc_date value;
    ft_u8 padding[2];
} fs_calendar_date_slot;
_Static_assert(sizeof(fs_calendar_clock)==14 && _Alignof(fs_calendar_clock)==2 &&
               offsetof(fs_calendar_clock,second)==0 && offsetof(fs_calendar_clock,minute)==2 &&
               offsetof(fs_calendar_clock,hour)==4 && offsetof(fs_calendar_clock,day)==6 &&
               offsetof(fs_calendar_clock,month)==8 && offsetof(fs_calendar_clock,weekday)==10 &&
               offsetof(fs_calendar_clock,year)==12, "original seven-word clock");
_Static_assert(sizeof(fs_calendar_date_slot)==8 && sizeof(fs_calendar_time_slot)==8 &&
               offsetof(fs_calendar_time_slot,hour)==0 && offsetof(fs_calendar_time_slot,minute)==1 &&
               offsetof(fs_calendar_time_slot,second)==2 && offsetof(time_settings_rtc_date,year)==0 &&
               offsetof(time_settings_rtc_date,month)==2 && offsetof(time_settings_rtc_date,week)==4 &&
               offsetof(time_settings_rtc_time,hour)==0 && offsetof(time_settings_rtc_time,minute)==1 &&
               offsetof(time_settings_rtc_time,second)==2, "RTC byte lanes");
unsigned native_fs_read_clock_record(fs_calendar_clock *);
/* Keep the original arithmetic and narrow only at each write. Odd seconds
 * are recorded separately by the two create-entry paths. */
static inline __attribute__((always_inline)) unsigned fs_calendar_time(const fs_calendar_clock *c)
{
    return ((unsigned)c->hour<<11)+((unsigned)c->minute<<5)+(c->second>>1);
}
static inline __attribute__((always_inline)) unsigned fs_calendar_date(const fs_calendar_clock *c)
{
    return ((c->year-1980u)<<9)+((unsigned)c->month<<5)+c->day;
}
unsigned native_fs_packed_time(short,short);
int native_fs_stat_file(ft_fat_file*,struct _stat*);
int native_fs_stat_core(ft_u32,struct _stat*);
int native_fs_cluster_is_open(ft_fat_file*);
int native_fs_access_core(ft_u32,int);
int native_fs_access(const char*,int);
long native_fs_ftell(struct u_FAT_FILE*);
int native_fs_feof(struct u_FAT_FILE*);
int native_fs_ferror(struct u_FAT_FILE*);
void native_fs_clearerr(struct u_FAT_FILE*);
#endif
