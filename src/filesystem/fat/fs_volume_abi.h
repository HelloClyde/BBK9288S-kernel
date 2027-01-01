/* SPDX-License-Identifier: Apache-2.0 */
#ifndef PRIVATE_FS_VOLUME_ABI_H
#define PRIVATE_FS_VOLUME_ABI_H
#include "native_fs_path_calls.h"
#include "fs_read_queries_abi.h"
#include "native_fs_format_contract.h"
extern volatile ft_u16 native_fs_fat_copies;
extern volatile ft_u16 native_fs_next_free_hint;
extern volatile ft_u32 native_fs_volume_start,native_fs_volume_sectors,native_fs_device_sectors;
extern volatile ft_u32 native_fs_format_gate;
extern const volatile ft_u8 native_fs_format_MBR[512],native_fs_format_BPB[512];
extern const volatile ft_u8 native_fs_format_default_label[11],native_fs_format_boot_label[11];
#include "native_fs_physical_io.h"
int native_fs_device_format(ft_progress_callback);
unsigned native_fs_device_sector_count(void);
int native_fs_allocate_directory_cache(void);
int native_fs_allocate_cluster_cache(void);
int native_fs_allocate_FAT_cache(void);
int native_fs_decode_boot_sector(const ft_u8*,int);
int native_fs_load_boot_sector(ft_u8*);
int native_fs_init(void);
#endif
