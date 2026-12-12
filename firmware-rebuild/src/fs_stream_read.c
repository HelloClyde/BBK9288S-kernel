/* SPDX-License-Identifier: Apache-2.0
 * Original read and seek policy. Actual FAT/cache/copy providers execute;
 * the native EOF, current-cluster and stale-buffer/error transitions remain.
 */
#include "fs_read_abi.h"
FT_FN(native_fs_fread_core)
unsigned native_fs_fread_core(ft_u32 destination,unsigned size,unsigned count,ft_fat_file *file)
{
    unsigned remaining=size*count;
    if(!remaining)return 0;
    ft_u32 f=(ft_u32)file;
    unsigned flags=FA_H(f+62);
    if(flags&0x2000)return 0;
    ft_u32 buffer=FA_W(f+36),cluster=FA_W(f+72);
    unsigned length=FA_W(f+32),position=FA_W(f+56),bytes=native_fs_cluster_bytes;
    unsigned offset=position%bytes,last_index=(length+bytes-1u)/bytes-1u;
    unsigned list_index=(flags&0x100)?position/bytes:0;
    if(FA_W(f+76)){
        if(native_fs_read_directory_cluster(0,(ft_u16)cluster,buffer)==-1)return 0;
        FA_W(f+76)=0;
    }
    for(;;){
        bytes=native_fs_cluster_bytes;
        unsigned available;
        if(last_index==position/bytes && length%bytes)available=length%bytes-offset;
        else available=bytes-offset;
        unsigned taken=remaining<=available?remaining:available;
        native_fs_dma_copy(destination,buffer+offset,taken);
        remaining-=taken;position+=taken;offset+=taken;
        if(position>=length){flags|=0x2000;break;}
        if(!remaining)break;
        destination+=taken;++list_index;offset=0;
        if(flags&0x100)cluster=FA_H(FA_W(f+68)+list_index*2u);
        else cluster=(ft_u16)native_fs_next_cluster(0,(ft_u16)cluster);
        if(native_fs_read_directory_cluster(0,(ft_u16)cluster,buffer)==-1)break;
    }
    ++list_index;
    if(native_fs_cluster_bytes==offset){
        if(flags&0x100)cluster=FA_H(FA_W(f+68)+list_index*2u);
        else cluster=(ft_u16)native_fs_next_cluster(0,(ft_u16)cluster);
        FA_W(f+76)=1;
    }
    FA_H(f+62)=(ft_u16)flags;FA_W(f+72)=cluster;FA_W(f+56)=position;
    return count-remaining/size;
}

FT_FN(native_fs_fread)
unsigned long native_fs_fread(void *destination,unsigned long size,unsigned long count,struct u_FAT_FILE *stream)
{
    if(!native_fs_initialized){native_fs_fat_errno=16;return ~0u;}
    native_ros_twai_sem(1,-1);
    unsigned result=native_fs_fread_core((ft_u32)destination,size,count,(ft_fat_file*)stream);
    native_ros_sig_sem(1);return result;
}

FT_FN(native_fs_fseek)
long native_fs_fseek(struct u_FAT_FILE *stream,long displacement,int whence)
{
    if(!native_fs_initialized){native_fs_fat_errno=16;return -1;}
    ft_u32 f=(ft_u32)stream;
    native_ros_twai_sem(1,-1);
    unsigned previous=FA_W(f+56);
    if(whence==0)FA_W(f+56)=(unsigned)displacement;
    else if(whence==1)FA_W(f+56)=FA_W(f+56)+(unsigned)displacement;
    else if(whence==2)FA_W(f+56)=FA_W(f+32)+(unsigned)displacement;
    else{native_ros_sig_sem(1);return -1;}
    unsigned position=FA_W(f+56),length=FA_W(f+32);
    /* Original unsigned bound check comes before the signed-negative check. */
    if(position>length)FA_W(f+56)=length;
    else if((int)position<0)FA_W(f+56)=0;
    position=FA_W(f+56);
    if(position>=FA_W(f+32))FA_H(f+62)|=0x2000;
    else FA_H(f+62)&=0xdfff;
    int bytes=(int)native_fs_cluster_bytes;
    int delta=(int)((unsigned)((int)position/bytes)-(unsigned)((int)previous/bytes));
    if(delta){
        FA_H(f+50)=0;
        if(delta<0){
            delta=(int)FA_W(f+56)/bytes;
            FA_W(f+72)=FA_H(f+30);
        }
        if(FA_H(f+62)&0x100){
            int index=(int)FA_W(f+56)/(int)native_fs_cluster_bytes;
            FA_W(f+72)=FA_H(FA_W(f+68)+(unsigned)index*2u);
        }else for(int i=0;i<delta;++i)FA_W(f+72)=(ft_u16)native_fs_next_cluster(0,FA_H(f+72));
        FA_W(f+76)=1;
    }
    native_ros_sig_sem(1);return (long)FA_W(f+56);
}
