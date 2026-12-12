/* SPDX-License-Identifier: Apache-2.0 - original FS attribute/query ABI. */
#ifndef PRIVATE_FS_ATTRIBUTES_ABI_H
#define PRIVATE_FS_ATTRIBUTES_ABI_H
#include "fs_first_abi.h"
struct _stat;
struct u_FAT_FILE;
#define FA_H(a) (*(volatile ft_u16*)(ft_u32)(a))
#define FA_W(a) (*(volatile ft_u32*)(ft_u32)(a))
extern volatile int native_fs_path_errno;
extern const volatile ft_u8 native_fs_month_days[12];
extern ft_u32 native_runtime_memcpy(ft_u32,ft_u32,unsigned);
extern void native_rtc_read_calendar(ft_u32,ft_u32);
unsigned native_fs_read_clock_record(ft_u16*);
unsigned native_fs_packed_time(short,short);
int native_fs_stat_file(ft_fat_file*,struct _stat*);
int native_fs_stat_core(ft_u32,struct _stat*);
int native_fs_stat(char*,struct _stat*);
int native_fs_cluster_is_open(ft_fat_file*);
int native_fs_access_core(ft_u32,int);
int native_fs_access(const char*,int);
long native_fs_ftell(struct u_FAT_FILE*);
int native_fs_feof(struct u_FAT_FILE*);
int native_fs_ferror(struct u_FAT_FILE*);
void native_fs_clearerr(struct u_FAT_FILE*);
#endif
