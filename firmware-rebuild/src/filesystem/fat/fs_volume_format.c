/* SPDX-License-Identifier: Apache-2.0 - fixed device FS format policy.
 * Device management remains an explicit, separately modeled native boundary.
 * Partial FAT/root/MBR/BPB writes and format-gate failure order are preserved.
 */
#include "fs_volume_abi.h"
#include "native_fs_boot_records.h"
FT_FN(native_fs_format)
int native_fs_format(const char *label,ft_progress_callback callback)
{
    unsigned char buffer[FS_BOOT_SECTOR_BYTES] __attribute__((aligned(4)));
    if((ft_u32)label==1){label=0;callback=0;}
    if(native_fs_device_format(callback)==-1)return -1;
    native_fs_volume_start=FS_BOOT_LBA;
    unsigned total=native_fs_device_sector_count()-(unsigned)FS_BOOT_LBA;
    native_fs_volume_sectors=total;native_fs_sectors_per_cluster=32;
    unsigned used=(ft_u16)((total>>5)+2u);used>>=8;
    unsigned fat=(used+255u)&0xff00u;
    native_fs_fat_kind=FS_PARTITION_FAT16;native_fs_fat_copies=2;native_fs_sectors_per_fat=fat;
    native_fs_cluster_bytes=native_fs_sectors_per_cluster*(unsigned)FS_BOOT_SECTOR_BYTES;
    native_fs_root_sectors=32;native_fs_first_fat=256;
    native_fs_second_fat=256+(ft_u16)fat;
    native_fs_first_root_sector=native_fs_second_fat+(ft_u16)fat;
    native_fs_first_data_sector=native_fs_first_root_sector+32u;
    native_fs_next_free_hint=2;native_fs_end_cluster=native_boot_ram_storage.end_marker[FS_PARTITION_FAT16];
    native_fs_cluster_count=(int)native_fs_volume_sectors/(int)native_fs_sectors_per_cluster;
    native_runtime_memset((ft_u32)buffer,0,FS_BOOT_SECTOR_BYTES);
    for(unsigned i=1;i<used;++i){
        if(native_fs_block_write(0,i+256u,1,(ft_u32)buffer)==-1)return -1;
        if(native_fs_block_write(0,i+256u+fat,1,(ft_u32)buffer)==-1)return -1;
    }
    for(unsigned i=1;i<=31;++i)
        if(native_fs_block_write(0,i+256u+fat*2u,1,(ft_u32)buffer)==-1)return -1;
    *(ft_u16*)buffer=0xf8ff;*(ft_u16*)(buffer+2)=0xffff;
    if(native_fs_block_write(0,256,1,(ft_u32)buffer)==-1)return -1;
    if(native_fs_block_write(0,256+fat,1,(ft_u32)buffer)==-1)return -1;
    if(label){
        for(unsigned i=0;i<=10;++i){if(*label)buffer[i]=(ft_u8)*label++;else buffer[i]=32;}
    }else native_runtime_memcpy((ft_u32)buffer,(ft_u32)native_fs_format_default_label,11);
    buffer[11]=8;
    if(native_fs_block_write(0,256+fat*2u,1,(ft_u32)buffer)==-1)return -1;
    native_runtime_memcpy((ft_u32)buffer,(ft_u32)native_fs_format_MBR,FS_BOOT_SECTOR_BYTES);
    unsigned sectors=native_fs_volume_sectors,geometry=(ft_u16)(sectors>>11);
    buffer[FS_MBR_PART0(end_sector_cylinder)]|=(geometry>>8)<<6;buffer[FS_MBR_PART0(end_cylinder)]=geometry;
    buffer[FS_MBR_PART0(sectors[0])]=(ft_u8)sectors;buffer[FS_MBR_PART0(sectors[1])]=(ft_u8)(sectors>>8);buffer[FS_MBR_PART0(sectors[2])]=(ft_u8)(sectors>>16);buffer[FS_MBR_PART0(sectors[3])]=(ft_u8)(sectors>>24);
    native_fs_format_gate=0xfffff317u;
    int result=native_fs_block_write(0,0,1,(ft_u32)buffer);
    if(result==-1){native_fs_format_gate=1;return result;}
    native_fs_format_gate=1;
    native_runtime_memcpy((ft_u32)buffer,(ft_u32)native_fs_format_BPB,FS_BOOT_SECTOR_BYTES);
    native_runtime_memcpy((ft_u32)buffer+FS_BPB(label),(ft_u32)native_fs_format_boot_label,11);
    buffer[FS_BPB(sectors_per_cluster)]=32;buffer[FS_BPB(reserved_sectors[0])]=224;buffer[FS_BPB(reserved_sectors[1])]=0;
    buffer[FS_BPB(fat_sectors[0])]=fat;buffer[FS_BPB(fat_sectors[1])]=fat>>8;
    sectors=native_fs_volume_sectors;
    buffer[FS_BPB(sectors32[0])]=sectors;buffer[FS_BPB(sectors32[1])]=sectors>>8;buffer[FS_BPB(sectors32[2])]=sectors>>16;buffer[FS_BPB(sectors32[3])]=sectors>>24;
    native_fs_format_gate=0xfffff317u;
    result=native_fs_block_write(0,FS_BOOT_LBA,1,(ft_u32)buffer);
    if(result==-1){native_fs_format_gate=1;return result;}
    native_fs_format_gate=1;
    if(callback)callback(100);
    return native_fs_refresh_cache();
}

/* Original NOLOAD state. Startup and runtime writes remain explicit. */
__attribute__((used,aligned(4),section(".bss.native_fs_format_gate")))
__typeof__(native_fs_format_gate) native_fs_format_gate;
_Static_assert(sizeof(native_fs_format_gate)==4,"native_fs_format_gate extent");
