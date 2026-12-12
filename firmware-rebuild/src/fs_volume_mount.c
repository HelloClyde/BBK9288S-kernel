/* SPDX-License-Identifier: Apache-2.0 - BPB, cache allocation and mount order. */
#include "fs_volume_abi.h"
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
        ft_u32 buffer=native_runtime_malloc(512);r->buffer=buffer;
        if(!buffer){native_fs_fat_errno=1;return -1;}
    }return 0;
}

FT_FN(native_fs_allocate_cluster_cache)
int native_fs_allocate_cluster_cache(void)
{
    for(unsigned bank=0;bank<2;++bank)for(unsigned i=0;i<2;++i){
        volatile ft_cluster_record *r=&native_fs_cluster_cache[bank][i];
        r->drive=-1;r->cluster=0;r->hits=0;r->dirty=0;
        ft_u32 buffer=native_runtime_malloc(native_fs_cluster_bytes);r->buffer=buffer;
        if(!buffer){native_fs_fat_errno=1;return -1;}
    }return 0;
}

FT_FN(native_fs_allocate_FAT_cache)
int native_fs_allocate_FAT_cache(void)
{
    for(unsigned i=0;i<8;++i){
        volatile ft_sector_record *r=&native_fs_fat_cache[i];
        r->drive=0;r->sector=native_fs_first_fat+i;r->hits=0;r->dirty=0;
        ft_u32 buffer=native_runtime_malloc(512);r->buffer=buffer;
        if(!buffer){native_fs_fat_errno=1;return -1;}
        if((short)native_fs_block_read(0,native_fs_first_fat+i,1,buffer)==-1){native_fs_fat_errno=197;return -1;}
    }return 0;
}

FT_FN(native_fs_decode_boot_sector)
int native_fs_decode_boot_sector(const ft_u8 *boot,int drive)
{
    if(!boot || drive>0 || drive<0)return -1;
    unsigned reserved=read16(boot+14);
    unsigned copies=boot[16];native_fs_fat_copies=copies;
    if(copies-1u<=1u){
        unsigned root_entries=read16(boot+17);
        native_fs_sectors_per_fat=(unsigned)boot[23]<<8;
        native_fs_sectors_per_fat=native_fs_sectors_per_fat|boot[22];
        native_fs_sectors_per_cluster=boot[13];
        if(!native_fs_sectors_per_cluster)return -1;
        native_fs_cluster_bytes=native_fs_sectors_per_cluster*512u;
        native_fs_root_sectors=(int)root_entries>>4;
        unsigned data=native_fs_volume_sectors-native_fs_sectors_per_fat*native_fs_fat_copies;
        data-=native_fs_root_sectors;data-=reserved;
        native_fs_cluster_count=(int)data/(int)native_fs_sectors_per_cluster;
        if(native_fs_cluster_count<=0xff4)native_fs_fat_kind=1;
        else if(native_fs_cluster_count<=0xfff4)native_fs_fat_kind=6;
        else{native_fs_fat_kind=11;return -1;}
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
    native_fs_end_cluster=native_fs_end_thresholds[native_fs_fat_kind];return 0;
}

FT_FN(native_fs_load_boot_sector)
int native_fs_load_boot_sector(ft_u8 *buffer)
{
    if(native_fs_block_read(0,32,1,(ft_u32)buffer)==-1){native_fs_fat_errno=194;return -1;}
    unsigned small=read16(buffer+19);
    native_fs_volume_sectors=small?small:read32(buffer+32);
    native_fs_volume_start=32;
    if(native_fs_decode_boot_sector(buffer,0)==-1){native_fs_fat_errno=194;return -1;}
    return 0;
}

FT_FN(native_fs_init)
int native_fs_init(void)
{
    unsigned char sector[512] __attribute__((aligned(4)));
    /* A failed first read may leave the buffer untouched. These are the
     * only bytes inspected before the second, checked boot-sector read. */
    sector[0]=0;sector[510]=0;sector[511]=0;
    native_fs_initialized=0;
    if(native_fs_device_init())return -1;
    native_fs_block_read(0,32,1,(ft_u32)sector);
    if(sector[0]!=0xe9 && sector[0]!=0xeb && sector[510]!=0x55 && sector[511]!=0xaa)return -2;
    native_runtime_memset((ft_u32)native_fs_file_table,0,400);
    if((short)native_fs_load_boot_sector(sector)==-1){native_fs_fat_errno=193;return -4;}
    if(native_fs_allocate_cluster_cache()==-1){native_fs_drive_count=0;native_fs_fat_errno=200;return -5;}
    if(native_fs_allocate_FAT_cache()==-1){native_fs_drive_count=0;native_fs_fat_errno=204;return -6;}
    if(native_fs_allocate_directory_cache()==-1){native_fs_drive_count=0;native_fs_fat_errno=202;return -7;}
    if(native_fs_paths_initialize()==-1)return -8;
    native_fs_drive_count=1;native_fs_initialized=1;return 0;
}
