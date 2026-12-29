/* SPDX-License-Identifier: Apache-2.0
 * Absolute reads use a private sector buffer, without changing stream state.
 * Narrowing, signed division/comparison and original I/O failure order remain.
 */
#include "native_fs_fat_errors.h"
#include "native_fs_read_stream.h"
#include "fs_read_queries_abi.h"
FT_FN(native_fs_read_cluster)
int native_fs_read_cluster(int drive,ft_u16 cluster,unsigned long sector_count,void *buffer)
{
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return -1;}
    unsigned count=sector_count;
    if(!count)count=native_fs_sectors_per_cluster;
    native_ros_twai_sem(ROS_SEM_FILESYSTEM,ROS_SEM_WAIT_FOREVER);
    unsigned sector=native_fs_cluster_to_sector((short)drive,cluster);
    int result=native_fs_block_read(drive,sector,(ft_u8)count,(ft_u32)buffer);
    native_ros_sig_sem(ROS_SEM_FILESYSTEM);return result;
}

FT_FN(native_fs_abs_read)
unsigned long native_fs_abs_read(void *destination,unsigned long displacement,unsigned long length,struct u_FAT_FILE *stream)
{
    ft_u32 f=(ft_u32)stream,out=(ft_u32)destination;
    unsigned last_index=(unsigned)((int)FS_FILE_VIEW(f).record.file_size/(int)native_fs_cluster_bytes);
    unsigned last_sector=(FS_FILE_VIEW(f).record.file_size>>9)&(native_fs_sectors_per_cluster-1u);
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return 0;}
    unsigned offset=displacement,remaining=length;
    if(offset>=FS_FILE_VIEW(f).record.file_size)return 0;
    if(offset+remaining>FS_FILE_VIEW(f).record.file_size)remaining=FS_FILE_VIEW(f).record.file_size-offset;
    unsigned bytes=native_fs_cluster_bytes;
    unsigned index=(unsigned)((int)offset/(int)bytes);
    offset%=bytes;
    unsigned sector_index=offset>>9;offset&=511u;
    unsigned total=0;ft_u16 cluster;
    if(FS_FILE_VIEW(f).flags&FS_STREAM_CLUSTER_LIST)cluster=FA_H(FS_FILE_LANE(f,cluster_list)+index*2u);
    else{
        cluster=FS_FILE_VIEW(f).record.first_cluster;
        for(ft_u16 i=0;i<index;i=(ft_u16)(i+1u))cluster=(ft_u16)native_fs_next_cluster(0,cluster);
    }
    unsigned sector=native_fs_cluster_to_sector(0,cluster)+sector_index;
    unsigned char buffer[512] __attribute__((aligned(4)));
    while(native_fs_block_read(0,sector,1,(ft_u32)buffer)!=-1){
        int available;
        if(index==last_index && sector_index==last_sector){
            available=(int)((FS_FILE_VIEW(f).record.file_size&(native_fs_cluster_bytes-1u))-offset);
            if(available<0)available+=512;
        }else available=(int)(512u-offset);
        unsigned taken=(unsigned)available;
        if(available>(int)remaining)taken=remaining;
        native_fs_dma_copy(out,(ft_u32)buffer+offset,taken);
        total+=taken;remaining-=taken;
        if(!remaining)break;
        out+=taken;++sector_index;offset=0;
        if(sector_index==native_fs_sectors_per_cluster){
            sector_index=0;++index;
            if(FS_FILE_VIEW(f).flags&FS_STREAM_CLUSTER_LIST)cluster=FA_H(FS_FILE_LANE(f,cluster_list)+index*2u);
            else cluster=(ft_u16)native_fs_next_cluster(0,cluster);
            sector=native_fs_cluster_to_sector(0,cluster);
        }else ++sector;
    }
    return total;
}
