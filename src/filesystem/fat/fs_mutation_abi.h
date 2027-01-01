/* SPDX-License-Identifier: Apache-2.0 - remaining native stream/creation ABI. */
#ifndef PRIVATE_FS_MUTATION_ABI_H
#define PRIVATE_FS_MUTATION_ABI_H
#include "fs_read_abi.h"
_Static_assert(offsetof(ft_fat_file,nth_entry)==44 && offsetof(ft_fat_file,subdirectory_cluster)==46 && offsetof(ft_fat_file,nth_in_cluster)==48 && offsetof(ft_fat_file,last_cluster)==50,"root/subdirectory creation positions");
_Static_assert(offsetof(ft_fat_file,position)==56 && offsetof(ft_fat_file,flags)==62 && offsetof(ft_fat_file,cluster_list)==68 && offsetof(ft_fat_file,current_cluster)==72 && offsetof(ft_fat_file,empty)==76,"stream buffer and cursor fields");
_Static_assert(sizeof(unsigned long)==sizeof(unsigned) && sizeof(long)==4,"SDK size_t nominal unsigned long, C33 four-byte ABI");
extern volatile ft_u16 native_fs_next_free_hint;
int native_fs_set_next_cluster(int,unsigned,unsigned);
unsigned native_fs_allocate_cluster(int);
int native_fs_release_cluster_chain(int,unsigned);
ft_u32 native_fs_component_separator(ft_u32);
void native_fs_pack_short_entry_name(ft_u32,unsigned,ft_u32);
unsigned native_fs_decode_file_entry(ft_u32,int,ft_fat_file*);
unsigned native_fs_can_pack_short_name(ft_u32);
int native_fs_initialize_cluster(int,unsigned,unsigned,int);
int native_fs_create_root_short(int,ft_u32,ft_fat_file*,unsigned,ft_u32);
int native_fs_create_subdir_short(int,ft_u32,ft_fat_file*,unsigned);
int native_fs_create_root_lfn(int,ft_u32,ft_fat_file*,unsigned,ft_u32,volatile ft_lfn_cursor*);
int native_fs_create_subdir_lfn(int,ft_u32,ft_fat_file*,unsigned,volatile ft_lfn_cursor*);
int native_fs_write_lfn_entries(int,int,volatile ft_lfn_cursor*,ft_u32,ft_u32);
int native_fs_create_entry(ft_fat_file*,ft_u32,volatile ft_lfn_cursor*,unsigned);
unsigned native_fs_write_file_piece(ft_fat_file*,ft_u32,unsigned);
ft_fat_file *native_fs_fopen_core(ft_u32,ft_u32);
struct u_FAT_FILE *native_fs_fopen(const char*,const char*);
int native_fs_fclose_core(ft_fat_file*);
int native_fs_fclose(struct u_FAT_FILE*);
int native_fs_update(struct u_FAT_FILE*);
unsigned native_fs_fwrite_core(ft_u32,unsigned,unsigned,ft_fat_file*);
unsigned long native_fs_fwrite(const void*,unsigned long,unsigned long,struct u_FAT_FILE*);
#endif
