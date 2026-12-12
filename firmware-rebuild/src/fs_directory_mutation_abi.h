/* SPDX-License-Identifier: Apache-2.0 - native directory mutation service. */
#ifndef PRIVATE_FS_DIRECTORY_MUTATION_ABI_H
#define PRIVATE_FS_DIRECTORY_MUTATION_ABI_H
#include "fs_mutation_abi.h"
extern const volatile ft_u8 native_fs_rename_read_mode[4];
extern const volatile ft_u8 native_fs_rename_write_mode[4];
int native_fs_remove_core(ft_u32);
int native_fs_remove(const char*);
int native_fs_rename_core(ft_u32,ft_u32);
int native_fs_rename(const char*,const char*);
int native_fs_mkdir_core(ft_u32);
int native_fs_mkdir(const char*);
int native_fs_rmdir_core(ft_u32);
int native_fs_rmdir(const char*);
int native_fs_directory_chain_empty(int,unsigned,ft_u32);
int native_fs_delete_lfn_entries(int,int,volatile ft_lfn_cursor*,ft_u32);
int native_fs_mark_directory_entry_deleted(int,unsigned,unsigned,ft_u32);
void native_fs_prune_empty_directory_cluster(int,unsigned);
#endif
