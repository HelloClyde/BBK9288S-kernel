/* SPDX-License-Identifier: Apache-2.0 - fixed device FS format policy.
 * Device management remains an explicit, separately modeled native boundary.
 * Partial FAT/root/MBR/BPB writes and format-gate failure order are preserved.
 */
#include "fs_volume_abi.h"
FT_FN(native_fs_format)
int native_fs_format(const char *label,ft_progress_callback callback)
{
    unsigned char buffer[512] __attribute__((aligned(4)));
    if((ft_u32)label==1){label=0;callback=0;}
    if(native_fs_device_format(callback)==-1)return -1;
    native_fs_volume_start=32;
    unsigned total=native_fs_device_sector_count()-32u;
    native_fs_volume_sectors=total;native_fs_sectors_per_cluster=32;
    unsigned used=(ft_u16)((total>>5)+2u);used>>=8;
    unsigned fat=(used+255u)&0xff00u;
    native_fs_fat_kind=6;native_fs_fat_copies=2;native_fs_sectors_per_fat=fat;
    native_fs_cluster_bytes=native_fs_sectors_per_cluster*512u;
    native_fs_root_sectors=32;native_fs_first_fat=256;
    native_fs_second_fat=256+(ft_u16)fat;
    native_fs_first_root_sector=native_fs_second_fat+(ft_u16)fat;
    native_fs_first_data_sector=native_fs_first_root_sector+32u;
    native_fs_next_free_hint=2;native_fs_end_cluster=native_fs_end_thresholds[6];
    native_fs_cluster_count=(int)native_fs_volume_sectors/(int)native_fs_sectors_per_cluster;
    native_runtime_memset((ft_u32)buffer,0,512);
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
    native_runtime_memcpy((ft_u32)buffer,(ft_u32)native_fs_format_MBR,512);
    unsigned sectors=native_fs_volume_sectors,geometry=(ft_u16)(sectors>>11);
    buffer[452]|=(geometry>>8)<<6;buffer[453]=geometry;
    buffer[458]=(ft_u8)sectors;buffer[459]=(ft_u8)(sectors>>8);buffer[460]=(ft_u8)(sectors>>16);buffer[461]=(ft_u8)(sectors>>24);
    native_fs_format_gate=0xfffff317u;
    int result=native_fs_block_write(0,0,1,(ft_u32)buffer);
    if(result==-1){native_fs_format_gate=1;return result;}
    native_fs_format_gate=1;
    native_runtime_memcpy((ft_u32)buffer,(ft_u32)native_fs_format_BPB,512);
    native_runtime_memcpy((ft_u32)buffer+43,(ft_u32)native_fs_format_boot_label,11);
    buffer[13]=32;buffer[14]=224;buffer[15]=0;
    buffer[22]=fat;buffer[23]=fat>>8;
    sectors=native_fs_volume_sectors;
    buffer[32]=sectors;buffer[33]=sectors>>8;buffer[34]=sectors>>16;buffer[35]=sectors>>24;
    native_fs_format_gate=0xfffff317u;
    result=native_fs_block_write(0,32,1,(ft_u32)buffer);
    if(result==-1){native_fs_format_gate=1;return result;}
    native_fs_format_gate=1;
    if(callback)callback(100);
    return native_fs_refresh_cache();
}
