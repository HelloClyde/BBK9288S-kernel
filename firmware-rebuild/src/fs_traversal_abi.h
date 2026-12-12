/* SPDX-License-Identifier: Apache-2.0 - fixed FAT directory materialization ABI. */
#ifndef PRIVATE_FS_TRAVERSAL_ABI_H
#define PRIVATE_FS_TRAVERSAL_ABI_H
#include <stddef.h>
typedef unsigned ft_u32;typedef unsigned short ft_u16;typedef unsigned char ft_u8;
typedef struct {short drive;ft_u16 reserved;ft_u32 sector,buffer,hits,dirty;} ft_sector_record;
typedef struct {short drive;ft_u16 cluster;ft_u32 buffer,hits,dirty;} ft_cluster_record;
typedef struct {ft_u32 current,offset,previous,remaining;} ft_lfn_cursor;
_Static_assert(sizeof(void*)==4 && sizeof(ft_u32)==4 && sizeof(ft_u16)==2,"C33 ABI");
_Static_assert(sizeof(ft_sector_record)==20 && offsetof(ft_sector_record,sector)==4 && offsetof(ft_sector_record,buffer)==8 && offsetof(ft_sector_record,hits)==12 && offsetof(ft_sector_record,dirty)==16,"eight20-byte records");
_Static_assert(sizeof(ft_cluster_record)==16 && offsetof(ft_cluster_record,cluster)==2 && offsetof(ft_cluster_record,buffer)==4 && offsetof(ft_cluster_record,hits)==8 && offsetof(ft_cluster_record,dirty)==12,"parity bank cache");
_Static_assert(sizeof(ft_lfn_cursor)==16 && offsetof(ft_lfn_cursor,offset)==4 && offsetof(ft_lfn_cursor,previous)==8 && offsetof(ft_lfn_cursor,remaining)==12,"native LFN fifth-argument context");
#define FT_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define FT_B(a) (*(const volatile ft_u8*)(ft_u32)(a))
#define FT_OUT(a) (*(volatile ft_u8*)(ft_u32)(a))
extern volatile ft_sector_record native_fs_sector_cache[8],native_fs_fat_cache[8];
extern volatile ft_cluster_record native_fs_cluster_cache[2][2];
extern volatile ft_u16 native_fs_sectors_per_cluster,native_fs_sectors_per_fat,native_fs_cluster_bytes,native_fs_cluster_count,native_fs_end_cluster;
extern volatile ft_u32 native_fs_first_data_sector,native_fs_first_fat,native_fs_second_fat,native_fs_fat_errno;
extern volatile ft_u8 native_fs_fat_kind;
extern ft_u32 native_runtime_malloc(unsigned);extern void native_runtime_free(ft_u32);
/* Actual unrecovered block interface. No filesystem/name algorithm fixture. */
extern int native_fs_block_read(unsigned,unsigned,unsigned,ft_u32);
extern int native_fs_block_write(unsigned,unsigned,unsigned,ft_u32);
/* Recovered private copy/DMA helper; three unsigned C33 words. */
#include "native_fs_dma_copy.h"
unsigned native_fs_lfn_checksum(ft_u32);
int native_fs_lfn_materialize(int,int,volatile ft_lfn_cursor*,ft_u32,ft_u32);
int native_fs_read_directory_sector(int,unsigned,ft_u32);
unsigned native_fs_cluster_to_sector(int,unsigned);
unsigned native_fs_decode_directory_entry(ft_u32,ft_u32);
int native_fs_read_directory_cluster(int,unsigned,ft_u32);
unsigned native_fs_next_cluster(int,unsigned);
#endif
