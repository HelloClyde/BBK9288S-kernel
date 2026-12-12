/* SPDX-License-Identifier: Apache-2.0 - private original FindFirst/search ABI. */
#ifndef PRIVATE_FS_FIRST_ABI_H
#define PRIVATE_FS_FIRST_ABI_H
#include "fs_enumeration_abi.h"
typedef struct {short device;ft_u16 alignment;ft_u8 entry[32];ft_u32 buffer,root_sector;ft_u16 nth_entry,subdirectory_cluster,nth_in_cluster,last_cluster;int handle;int position;short drive;ft_u16 flags;int owner;ft_u32 cluster_list,current_cluster;int empty;} ft_fat_file;
_Static_assert(sizeof(ft_fat_file)==80 && offsetof(ft_fat_file,entry)==4 && offsetof(ft_fat_file,buffer)==36 && offsetof(ft_fat_file,root_sector)==40 && offsetof(ft_fat_file,handle)==52 && offsetof(ft_fat_file,drive)==60 && offsetof(ft_fat_file,owner)==64,"actual80-byte native/SDK FAT file layout");
extern volatile signed char native_fs_drive_count;
extern volatile ft_u32 native_fs_file_table[100];
extern ft_u32 native_runtime_strlen(ft_u32);
int native_fs_path_split_drive(ft_u32,ft_u32);
unsigned native_fs_name_ascii_equal(unsigned,unsigned);
unsigned native_fs_oem_pair_low(unsigned,unsigned);
unsigned native_fs_oem_pair_high(unsigned,unsigned);
unsigned native_fs_parse_drive(ft_u32,short*);
unsigned native_fs_name_needs_lfn(ft_u32);
unsigned native_fs_split_short_name(ft_u32,ft_u32,ft_u32);
unsigned native_fs_name_unit_count(ft_u32);
unsigned native_fs_uppercase_oem(ft_u32);
int native_fs_find_free_file_slot(void);
ft_u32 native_fs_match_component(int,int,volatile ft_lfn_cursor*,ft_u32,ft_u32);
int native_fs_find_directory(ft_fat_file*,ft_u32,volatile ft_lfn_cursor*,int);
int native_fs_findfirst_core(const char*,struct ffblk*,unsigned);
int native_fs_findfirst_checked(const char*,struct ffblk*,unsigned);
int native_fs_findfirst(const char*,unsigned,struct ffblk*);
#endif
