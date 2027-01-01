/* SPDX-License-Identifier: Apache-2.0 - BPB, cache allocation and mount order. */
#include "native_fs_fat_errors.h"
#include "fs_volume_abi.h"
#include "native_fs_boot_records.h"
static unsigned read16(const ft_u8 *p){return p[0]|(unsigned)p[1]<<8;}
static unsigned read32(const ft_u8 *p){return read16(p)|read16(p+2)<<16;}

FT_FN(native_fs_device_sector_count)
unsigned native_fs_device_sector_count(void){return native_fs_device_sectors;}

FT_FN(native_fs_allocate_directory_cache)
int native_fs_allocate_directory_cache(void)
{
    for(unsigned i=0;i<8;++i){
        volatile ft_sector_record *r=&native_fs_sector_cache[i];
        r->drive=-1;r->sector=0;r->hits=0;r->dirty=0;
        ft_u32 buffer=native_runtime_malloc(FS_BOOT_SECTOR_BYTES);r->buffer=buffer;
        if(!buffer){native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;}
    }
    return 0;
}

FT_FN(native_fs_allocate_cluster_cache)
int native_fs_allocate_cluster_cache(void)
{
    for(unsigned bank=0;bank<2;++bank)for(unsigned i=0;i<2;++i){
        volatile ft_cluster_record *r=&native_fs_cluster_cache[bank][i];
        r->drive=-1;r->cluster=0;r->hits=0;r->dirty=0;
        ft_u32 buffer=native_runtime_malloc(native_fs_cluster_bytes);r->buffer=buffer;
        if(!buffer){native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;}
    }
    return 0;
}

FT_FN(native_fs_allocate_FAT_cache)
int native_fs_allocate_FAT_cache(void)
{
    for(unsigned i=0;i<8;++i){
        volatile ft_sector_record *r=&native_fs_fat_cache[i];
        r->drive=0;r->sector=native_fs_first_fat+i;r->hits=0;r->dirty=0;
        ft_u32 buffer=native_runtime_malloc(FS_BOOT_SECTOR_BYTES);r->buffer=buffer;
        if(!buffer){native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;}
        if((short)native_fs_block_read(0,native_fs_first_fat+i,1,buffer)==-1){native_fs_fat_errno=FS_FAT_READ_FAILED;return -1;}
    }
    return 0;
}

FT_FN(native_fs_decode_boot_sector)
int native_fs_decode_boot_sector(const ft_u8 *boot,int drive)
{
    if(!boot || drive>0 || drive<0)return -1;
    unsigned reserved=read16(boot+FS_BPB(reserved_sectors));
    unsigned copies=boot[FS_BPB(fat_copies)];native_fs_fat_copies=copies;
    if(copies-1u<=1u){
        unsigned root_entries=read16(boot+FS_BPB(root_entries));
        native_fs_sectors_per_fat=(unsigned)boot[FS_BPB(fat_sectors[1])]<<8;
        native_fs_sectors_per_fat=native_fs_sectors_per_fat|boot[FS_BPB(fat_sectors[0])];
        native_fs_sectors_per_cluster=boot[FS_BPB(sectors_per_cluster)];
        if(!native_fs_sectors_per_cluster)return -1;
        native_fs_cluster_bytes=native_fs_sectors_per_cluster*(unsigned)FS_BOOT_SECTOR_BYTES;
        native_fs_root_sectors=(int)root_entries>>4;
        unsigned data=native_fs_volume_sectors-native_fs_sectors_per_fat*native_fs_fat_copies;
        data-=native_fs_root_sectors;data-=reserved;
        native_fs_cluster_count=(int)data/(int)native_fs_sectors_per_cluster;
        if(native_fs_cluster_count<=0xff4)native_fs_fat_kind=FS_PARTITION_FAT12;
        else if(native_fs_cluster_count<=0xfff4)native_fs_fat_kind=FS_PARTITION_FAT16;
        else{native_fs_fat_kind=FS_PARTITION_FAT32;return -1;}
        native_fs_first_fat=native_fs_volume_start+reserved;
        if(native_fs_fat_copies==2)native_fs_second_fat=native_fs_first_fat+native_fs_sectors_per_fat;
        else native_fs_second_fat=native_fs_first_fat;
        native_fs_first_root_sector=native_fs_second_fat+native_fs_sectors_per_fat;
        native_fs_first_data_sector=native_fs_first_root_sector+native_fs_root_sectors;
    }else{
        native_fs_fat_copies=0;native_fs_sectors_per_fat=0;native_fs_sectors_per_cluster=0;
        native_fs_cluster_bytes=0;native_fs_root_sectors=0;native_fs_cluster_count=0;
        native_fs_first_fat=0;native_fs_second_fat=0;native_fs_first_root_sector=0;native_fs_first_data_sector=0;
    }
    native_fs_next_free_hint=2;
    native_fs_end_cluster=native_boot_ram_storage.end_marker[native_fs_fat_kind];return 0;
}

FT_FN(native_fs_load_boot_sector)
int native_fs_load_boot_sector(ft_u8 *buffer)
{
    if(native_fs_block_read(0,FS_BOOT_LBA,1,(ft_u32)buffer)==-1){native_fs_fat_errno=FS_FAT_BOOT_SECTOR_FAILED;return -1;}
    unsigned small=read16(buffer+FS_BPB(sectors16));
    native_fs_volume_sectors=small?small:read32(buffer+FS_BPB(sectors32));
    native_fs_volume_start=FS_BOOT_LBA;
    if(native_fs_decode_boot_sector(buffer,0)==-1){native_fs_fat_errno=FS_FAT_BOOT_SECTOR_FAILED;return -1;}
    return 0;
}

FT_FN(native_fs_init)
int native_fs_init(void)
{
    unsigned char sector[FS_BOOT_SECTOR_BYTES] __attribute__((aligned(4)));
    /* A failed first read may leave the buffer untouched. These are the
     * only bytes inspected before the second, checked boot-sector read. */
    sector[FS_BPB(jump[0])]=0;sector[FS_BPB(trailer[0])]=0;sector[FS_BPB(trailer[1])]=0;
    native_boot_ram_storage.initialized=0;
    if(native_fs_InitializePhysicalMedia())return -1;
    native_fs_block_read(0,FS_BOOT_LBA,1,(ft_u32)sector);
    if(sector[FS_BPB(jump[0])]!=0xe9 && sector[FS_BPB(jump[0])]!=0xeb && sector[FS_BPB(trailer[0])]!=0x55 && sector[FS_BPB(trailer[1])]!=0xaa)return -2;
    native_runtime_memset((ft_u32)native_fs_file_table,0,sizeof(native_fs_file_table));
    if((short)native_fs_load_boot_sector(sector)==-1){native_fs_fat_errno=FS_FAT_MOUNT_FAILED;return -4;}
    if(native_fs_allocate_cluster_cache()==-1){native_fs_drive_count=0;native_fs_fat_errno=FS_FAT_CLUSTER_CACHE_FAILED;return -5;}
    if(native_fs_allocate_FAT_cache()==-1){native_fs_drive_count=0;native_fs_fat_errno=FS_FAT_ALLOCATION_TABLE_CACHE_FAILED;return -6;}
    if(native_fs_allocate_directory_cache()==-1){native_fs_drive_count=0;native_fs_fat_errno=FS_FAT_DIRECTORY_CACHE_FAILED;return -7;}
    if(native_fs_paths_initialize()==-1)return -8;
    native_fs_drive_count=1;native_boot_ram_storage.initialized=1;return 0;
}

/* No startup payload. The path, cache and mount routines initialize
 * these same slots as in the original. Use the consumer ABI exactly. */
__attribute__((used,aligned(4),section(".bss.native_fs_sector_cache")))
__typeof__(native_fs_sector_cache) native_fs_sector_cache;
_Static_assert(sizeof(native_fs_sector_cache)==160,"native_fs_sector_cache RAM extent");
__attribute__((used,aligned(4),section(".bss.native_fs_file_table")))
__typeof__(native_fs_file_table) native_fs_file_table;
_Static_assert(sizeof(native_fs_file_table)==400,"native_fs_file_table RAM extent");
__attribute__((used,aligned(1),section(".bss.native_fs_drive_count")))
__typeof__(native_fs_drive_count) native_fs_drive_count;
_Static_assert(sizeof(native_fs_drive_count)==1,"native_fs_drive_count RAM extent");
__attribute__((used,aligned(2),section(".bss.native_fs_sectors_per_cluster")))
__typeof__(native_fs_sectors_per_cluster) native_fs_sectors_per_cluster;
_Static_assert(sizeof(native_fs_sectors_per_cluster)==2,"native_fs_sectors_per_cluster RAM extent");
__attribute__((used,aligned(2),section(".bss.native_fs_sectors_per_fat")))
__typeof__(native_fs_sectors_per_fat) native_fs_sectors_per_fat;
_Static_assert(sizeof(native_fs_sectors_per_fat)==2,"native_fs_sectors_per_fat RAM extent");
__attribute__((used,aligned(2),section(".bss.native_fs_fat_copies")))
__typeof__(native_fs_fat_copies) native_fs_fat_copies;
_Static_assert(sizeof(native_fs_fat_copies)==2,"native_fs_fat_copies RAM extent");
__attribute__((used,aligned(2),section(".bss.native_fs_cluster_bytes")))
__typeof__(native_fs_cluster_bytes) native_fs_cluster_bytes;
_Static_assert(sizeof(native_fs_cluster_bytes)==2,"native_fs_cluster_bytes RAM extent");
__attribute__((used,aligned(4),section(".bss.native_fs_volume_start")))
__typeof__(native_fs_volume_start) native_fs_volume_start;
_Static_assert(sizeof(native_fs_volume_start)==4,"native_fs_volume_start RAM extent");
__attribute__((used,aligned(4),section(".bss.native_fs_first_fat")))
__typeof__(native_fs_first_fat) native_fs_first_fat;
_Static_assert(sizeof(native_fs_first_fat)==4,"native_fs_first_fat RAM extent");
__attribute__((used,aligned(4),section(".bss.native_fs_second_fat")))
__typeof__(native_fs_second_fat) native_fs_second_fat;
_Static_assert(sizeof(native_fs_second_fat)==4,"native_fs_second_fat RAM extent");
__attribute__((used,aligned(4),section(".bss.native_fs_first_root_sector")))
__typeof__(native_fs_first_root_sector) native_fs_first_root_sector;
_Static_assert(sizeof(native_fs_first_root_sector)==4,"native_fs_first_root_sector RAM extent");
__attribute__((used,aligned(4),section(".bss.native_fs_first_data_sector")))
__typeof__(native_fs_first_data_sector) native_fs_first_data_sector;
_Static_assert(sizeof(native_fs_first_data_sector)==4,"native_fs_first_data_sector RAM extent");
__attribute__((used,aligned(4),section(".bss.native_fs_volume_sectors")))
__typeof__(native_fs_volume_sectors) native_fs_volume_sectors;
_Static_assert(sizeof(native_fs_volume_sectors)==4,"native_fs_volume_sectors RAM extent");
__attribute__((used,aligned(2),section(".bss.native_fs_cluster_count")))
__typeof__(native_fs_cluster_count) native_fs_cluster_count;
_Static_assert(sizeof(native_fs_cluster_count)==2,"native_fs_cluster_count RAM extent");
__attribute__((used,aligned(2),section(".bss.native_fs_root_sectors")))
__typeof__(native_fs_root_sectors) native_fs_root_sectors;
_Static_assert(sizeof(native_fs_root_sectors)==2,"native_fs_root_sectors RAM extent");
__attribute__((used,aligned(1),section(".bss.native_fs_fat_kind")))
__typeof__(native_fs_fat_kind) native_fs_fat_kind;
_Static_assert(sizeof(native_fs_fat_kind)==1,"native_fs_fat_kind RAM extent");
__attribute__((used,aligned(4),section(".bss.native_fs_fat_errno")))
__typeof__(native_fs_fat_errno) native_fs_fat_errno;
_Static_assert(sizeof(native_fs_fat_errno)==4,"native_fs_fat_errno RAM extent");
__attribute__((used,aligned(2),section(".bss.native_fs_next_free_hint")))
__typeof__(native_fs_next_free_hint) native_fs_next_free_hint;
_Static_assert(sizeof(native_fs_next_free_hint)==2,"native_fs_next_free_hint RAM extent");
__attribute__((used,aligned(2),section(".bss.native_fs_end_cluster")))
__typeof__(native_fs_end_cluster) native_fs_end_cluster;
_Static_assert(sizeof(native_fs_end_cluster)==2,"native_fs_end_cluster RAM extent");
__attribute__((used,aligned(4),section(".bss.native_fs_cluster_cache")))
__typeof__(native_fs_cluster_cache) native_fs_cluster_cache;
_Static_assert(sizeof(native_fs_cluster_cache)==64,"native_fs_cluster_cache RAM extent");
__attribute__((used,aligned(4),section(".bss.native_fs_fat_cache")))
__typeof__(native_fs_fat_cache) native_fs_fat_cache;
_Static_assert(sizeof(native_fs_fat_cache)==160,"native_fs_fat_cache RAM extent");
__attribute__((used,aligned(4),section(".bss.native_fs_device_sectors")))
__typeof__(native_fs_device_sectors) native_fs_device_sectors;
_Static_assert(sizeof(native_fs_device_sectors)==4,"native_fs_device_sectors RAM extent");
