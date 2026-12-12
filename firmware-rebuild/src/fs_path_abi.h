/* SPDX-License-Identifier: Apache-2.0 - fixed 9288S FS path service ABI. */
#ifndef PRIVATE_FS_PATH_ABI_H
#define PRIVATE_FS_PATH_ABI_H
#include <stddef.h>
typedef unsigned fs_u32;
typedef int fs_i32;
typedef unsigned short fs_u16;
typedef unsigned char fs_u8;
typedef unsigned fs_addr;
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
extern volatile fs_addr native_fs_cwd_slots[4];
_Static_assert(sizeof(native_fs_cwd_slots)==16,"factory four-drive cwd pointer array");
extern fs_addr native_runtime_malloc(unsigned),native_runtime_strlen(fs_addr);
extern fs_addr native_runtime_strcpy(fs_addr,fs_addr),native_runtime_memset(fs_addr,unsigned,unsigned);
extern void native_runtime_free(fs_addr);
extern int native_fs_stat(char*,struct _stat*);
int native_fs_path_join(int,fs_addr,fs_addr);
int native_fs_path_split_drive(fs_addr,fs_addr);
int native_fs_path_select_directory(int,fs_addr);
int native_fs_chdir_core(fs_addr);
fs_addr native_fs_getcwd_core(fs_addr,int);
fs_addr native_fs_getdcwd_core(int,fs_addr,int);
int native_fs_getcwd2_core(fs_addr,int);
int native_fs_chdir(const char*);
char *native_fs_getcwd(char*,int);
char *native_fs_getdcwd(int,char*,int);
int native_fs_getcwd2(char*,int);
int native_fs_paths_initialize(void);
int native_fs_paths_reset_all(void);
int native_fs_paths_reset_drive(int);
#endif
