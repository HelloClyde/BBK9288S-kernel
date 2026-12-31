/* SPDX-License-Identifier: Apache-2.0
 * Original read and seek policy. Actual FAT/cache/copy providers execute;
 * the native EOF, current-cluster and stale-buffer/error transitions remain.
 */
#include "native_fs_fat_errors.h"
#include "native_fs_read_stream.h"
#include "fs_read_abi.h"
FT_FN(native_fs_fread_core)
unsigned native_fs_fread_core(ft_u32 destination,unsigned size,unsigned count,ft_fat_file *file)
{
    unsigned remaining=size*count;
    if(!remaining)return 0;
    ft_u32 f=(ft_u32)file;
    unsigned flags=FS_FILE_VIEW(f).flags;
    if(flags&FS_STREAM_EOF)return 0;
    ft_u32 buffer=FS_FILE_VIEW(f).buffer,cluster=FS_FILE_VIEW(f).current_cluster;
    unsigned length=FS_FILE_LANE(f,record.file_size),position=FS_FILE_LANE(f,position_bits),bytes=native_fs_cluster_bytes;
    unsigned offset=position%bytes,last_index=(length+bytes-1u)/bytes-1u;
    unsigned list_index=(flags&FS_STREAM_CLUSTER_LIST)?position/bytes:0;
    if(FS_FILE_VIEW(f).empty_bits){
        if(native_fs_read_directory_cluster(0,(ft_u16)cluster,buffer)==-1)return 0;
        FS_FILE_VIEW(f).empty_bits=0;
    }
    for(;;){
        bytes=native_fs_cluster_bytes;
        unsigned available;
        if(last_index==position/bytes && length%bytes)available=length%bytes-offset;
        else available=bytes-offset;
        unsigned taken=remaining<=available?remaining:available;
        native_fs_dma_copy(destination,buffer+offset,taken);
        remaining-=taken;position+=taken;offset+=taken;
        if(position>=length){flags|=FS_STREAM_EOF;break;}
        if(!remaining)break;
        destination+=taken;++list_index;offset=0;
        if(flags&FS_STREAM_CLUSTER_LIST)cluster=FA_H(FS_FILE_VIEW(f).cluster_list+list_index*2u);
        else cluster=(ft_u16)native_fs_next_cluster(0,(ft_u16)cluster);
        if(native_fs_read_directory_cluster(0,(ft_u16)cluster,buffer)==-1)break;
    }
    ++list_index;
    if(native_fs_cluster_bytes==offset){
        if(flags&FS_STREAM_CLUSTER_LIST)cluster=FA_H(FS_FILE_VIEW(f).cluster_list+list_index*2u);
        else cluster=(ft_u16)native_fs_next_cluster(0,(ft_u16)cluster);
        FS_FILE_VIEW(f).empty_bits=1;
    }
    FS_FILE_VIEW(f).flags=(ft_u16)flags;FS_FILE_VIEW(f).current_cluster=cluster;FS_FILE_LANE(f,position_bits)=position;
    return count-remaining/size;
}

FT_FN(native_fs_fread)
unsigned long native_fs_fread(void *destination,unsigned long size,unsigned long count,struct u_FAT_FILE *stream)
{
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return ~0u;}
    native_ros_twai_sem(ROS_SEM_FILESYSTEM,ROS_SEM_WAIT_FOREVER);
    unsigned result=native_fs_fread_core((ft_u32)destination,size,count,(ft_fat_file*)stream);
    native_ros_sig_sem(ROS_SEM_FILESYSTEM);return result;
}

FT_FN(native_fs_fseek)
long native_fs_fseek(struct u_FAT_FILE *stream,long displacement,int whence)
{
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return -1;}
    ft_u32 f=(ft_u32)stream;
    native_ros_twai_sem(ROS_SEM_FILESYSTEM,ROS_SEM_WAIT_FOREVER);
    unsigned previous=FS_FILE_LANE(f,position_bits);
    if(whence==0)FS_FILE_LANE(f,position_bits)=(unsigned)displacement;
    else if(whence==1)FS_FILE_LANE(f,position_bits)=FS_FILE_LANE(f,position_bits)+(unsigned)displacement;
    else if(whence==2)FS_FILE_LANE(f,position_bits)=FS_FILE_LANE(f,record.file_size)+(unsigned)displacement;
    else{native_ros_sig_sem(ROS_SEM_FILESYSTEM);return -1;}
    unsigned position=FS_FILE_LANE(f,position_bits),length=FS_FILE_LANE(f,record.file_size);
    /* Original unsigned bound check comes before the signed-negative check. */
    if(position>length)FS_FILE_LANE(f,position_bits)=length;
    else if((int)position<0)FS_FILE_LANE(f,position_bits)=0;
    position=FS_FILE_LANE(f,position_bits);
    if(position>=FS_FILE_LANE(f,record.file_size))FS_FILE_VIEW(f).flags|=FS_STREAM_EOF;
    else FS_FILE_VIEW(f).flags&=FS_STREAM_KEEP_NON_EOF;
    int bytes=(int)native_fs_cluster_bytes;
    int delta=(int)((unsigned)((int)position/bytes)-(unsigned)((int)previous/bytes));
    if(delta){
        FS_FILE_VIEW(f).last_cluster=0;
        if(delta<0){
            delta=(int)FS_FILE_LANE(f,position_bits)/bytes;
            FS_FILE_VIEW(f).current_cluster=FS_FILE_VIEW(f).record.first_cluster;
        }
        if(FS_FILE_VIEW(f).flags&FS_STREAM_CLUSTER_LIST){
            int index=(int)FS_FILE_LANE(f,position_bits)/(int)native_fs_cluster_bytes;
            FS_FILE_VIEW(f).current_cluster=FA_H(FS_FILE_VIEW(f).cluster_list+(unsigned)index*2u);
        }else for(int i=0;i<delta;++i)FS_FILE_VIEW(f).current_cluster=(ft_u16)native_fs_next_cluster(0,FS_FILE_VIEW(f).cluster_low);
        FS_FILE_VIEW(f).empty_bits=1;
    }
    native_ros_sig_sem(ROS_SEM_FILESYSTEM);return (long)FS_FILE_LANE(f,position_bits);
}
