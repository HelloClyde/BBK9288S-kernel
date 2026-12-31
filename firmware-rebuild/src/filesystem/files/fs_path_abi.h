/* SPDX-License-Identifier: Apache-2.0 - fixed 9288S FS path service ABI. */
#ifndef PRIVATE_FS_PATH_ABI_H
#define PRIVATE_FS_PATH_ABI_H
#include "native_fs_path_calls.h"
#include <stddef.h>
typedef unsigned fs_u32;
typedef int fs_i32;
typedef unsigned short fs_u16;
typedef unsigned char fs_u8;
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define BYTE(a) (*(volatile fs_u8*)(fs_addr)(a))
#ifndef _FSYSTEM_H_
struct _stat {
    fs_u16 st_dev,st_mode,st_rdev;
    fs_u32 st_size,st_atime,st_mtime,st_ctime;
};
#endif
typedef struct _stat fs_path_stat_record;
_Static_assert(sizeof(fs_u32)==4 && sizeof(void*)==4,"C33 pointer/word ABI");
_Static_assert(sizeof(fs_path_stat_record)==24 && offsetof(fs_path_stat_record,st_mode)==2 &&
               offsetof(fs_path_stat_record,st_rdev)==4 && offsetof(fs_path_stat_record,st_size)==8 &&
               offsetof(fs_path_stat_record,st_ctime)==20,"SDK fsystem.h _stat ABI");
extern volatile fs_i32 native_fs_current_drive,native_fs_path_errno;
/* 020781A8..020781C6 allocates four slots, each with a 522-byte backing. */
#include "native_boot_io.h"
_Static_assert(sizeof(native_boot_ram_storage.cwd_slots)==16,"factory four-drive cwd pointer array");
extern fs_addr native_runtime_malloc(unsigned);
#include "native_runtime_bytes.h"
extern void native_runtime_free(fs_addr);
int native_fs_path_join(int,fs_addr,fs_addr);
int native_fs_path_select_directory(int,fs_addr);
int native_fs_chdir_core(fs_addr);
fs_addr native_fs_getcwd_core(fs_addr,int);
fs_addr native_fs_getdcwd_core(int,fs_addr,int);
int native_fs_getcwd2_core(fs_addr,int);
int native_fs_chdir(const char*);
char *native_fs_getcwd(char*,int);
char *native_fs_getdcwd(int,char*,int);
int native_fs_getcwd2(char*,int);
int native_fs_paths_reset_all(void);
int native_fs_paths_reset_drive(int);
#endif
