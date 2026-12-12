/* SPDX-License-Identifier: Apache-2.0 - original FS writeback/stream ABI. */
#ifndef PRIVATE_FS_STREAM_ABI_H
#define PRIVATE_FS_STREAM_ABI_H
#include "fs_attributes_abi.h"
unsigned native_fs_encode_directory_entry(ft_u32,ft_u32);
int native_fs_write_directory_sector(int,unsigned,ft_u32);
int native_fs_write_directory_cluster(int,unsigned,ft_u32);
int native_fs_update_file_entry(ft_fat_file*);
int native_fs_flush_clusters(void);
int native_fs_flush_FAT(void);
int native_fs_flush_directory_sectors(void);
int native_fs_flush_cache_core(void);
int native_fs_flush_cache(void);
int native_fs_reset_directory_cache(void);
int native_fs_reset_cluster_cache(void);
int native_fs_reload_FAT_cache(void);
int native_fs_refresh_cache(void);
#endif
