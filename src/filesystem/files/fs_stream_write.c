/* SPDX-License-Identifier: Apache-2.0 - actual FAT file-piece and stream writes. */
#include "native_fs_fat_errors.h"
#include "native_fs_stream_flags.h"
#include "fs_mutation_abi.h"
extern unsigned __udivsi3(unsigned,unsigned);

/* The original embeds this aligned, forward copy twice. Word/halfword
 * granularity matters when source overlaps the live buffer or handle.
 * Its odd/odd zero-count path still copies its first byte. */
static ft_u32 copy_piece(ft_u32 target,ft_u32 *source,unsigned count)
{
    ft_u32 from=*source;
    if(!(target&3u) && !(from&3u)){
        unsigned words=count>>2;
        while(words--){unsigned value=FA_W(from);from+=4;FA_W(target)=value;target+=4;}
        count&=3u;
    }else if(!(target&1u) && !(from&1u)){
        unsigned halves=count>>1;
        while(halves--){unsigned value=FA_H(from);from+=2;FA_H(target)=(ft_u16)value;target+=2;}
        count&=1u;
    }else if((target&1u) && (from&1u)){
        FT_OUT(target++)=FT_B(from++);
        int left=(int)count-1;
        if(!(target&3u) && !(from&3u)){
            int words=left/4;
            for(int i=0;i<words;++i){unsigned value=FA_W(from);from+=4;FA_W(target)=value;target+=4;}
            left-=words*4;
        }else{
            int halves=left/2;
            for(int i=0;i<halves;++i){unsigned value=FA_H(from);from+=2;FA_H(target)=(ft_u16)value;target+=2;}
            left-=halves*2;
        }
        while(left-->0)FT_OUT(target++)=FT_B(from++);
        *source=from;return target;
    }
    while(count--)FT_OUT(target++)=FT_B(from++);
    *source=from;return target;
}

FT_FN(native_fs_write_file_piece)
unsigned native_fs_write_file_piece(ft_fat_file *file,ft_u32 source,unsigned raw_count)
{
    unsigned count=(ft_u16)raw_count,old_position=(unsigned)file->position;
    unsigned quotient=(ft_u16)((int)old_position/(int)native_fs_cluster_bytes);
    unsigned offset=(ft_u16)((ft_u16)file->position-quotient*native_fs_cluster_bytes);
    int drive=file->drive;
    unsigned current;
    if(!file->last_cluster){
        current=FS_FILE_VIEW(file).record.first_cluster;
        if(!current){
            current=(ft_u16)native_fs_allocate_cluster(drive);
            if(!current){native_fs_fat_errno=FS_FAT_NO_FREE_CLUSTER;return 0;}
            FS_FILE_VIEW(file).record.first_cluster=(ft_u16)current;
        }
        while(quotient){
            if((ft_u16)native_fs_next_cluster(drive,current)>=native_fs_end_cluster){
                unsigned fresh=(ft_u16)native_fs_allocate_cluster(drive);
                if(!fresh || native_fs_set_next_cluster(drive,current,fresh)==-1)return 0;
            }
            current=(ft_u16)native_fs_next_cluster(drive,current);
            quotient=(ft_u16)(quotient-1u);
        }
        file->last_cluster=(ft_u16)current;
    }else{
        current=file->last_cluster;
        if((unsigned)file->position==FS_FILE_LANE(file,record.file_size) && !offset){
            unsigned fresh=(ft_u16)native_fs_allocate_cluster(drive);
            if(!fresh || native_fs_set_next_cluster(drive,current,fresh)==-1)return 0;
            current=(ft_u16)native_fs_next_cluster(drive,current);
            file->last_cluster=(ft_u16)current;
        }
    }
    if(native_fs_read_directory_cluster(drive,current,file->buffer)==-1)return 0;
    unsigned first=(ft_u16)(native_fs_cluster_bytes-offset),remaining=0;
    if(count<first)first=count;else remaining=(ft_u16)(count-first);
    ft_u32 target=file->buffer+offset;
    target=copy_piece(target,&source,first);
    file->position=(int)((unsigned)file->position+first);
    unsigned total=first;
    if(native_fs_write_directory_cluster(drive,current,file->buffer)==-1){
        file->position=(int)((unsigned)file->position-first);return 0;
    }
    if(remaining){
        if((ft_u16)native_fs_next_cluster(drive,current)>=native_fs_end_cluster){
            unsigned flags=file->flags;
            if((flags&FS_STREAM_BINARY) || ((flags&FS_STREAM_TEXT) && target>=file->buffer+native_fs_cluster_bytes)){
                unsigned fresh=(ft_u16)native_fs_allocate_cluster(drive);
                if(!fresh || native_fs_set_next_cluster(drive,current,fresh)==-1)return total;
            }
        }
        current=(ft_u16)native_fs_next_cluster(drive,current);
        if(native_fs_read_directory_cluster(drive,current,file->buffer)==-1)return total;
        target=copy_piece(file->buffer,&source,remaining);
        file->position=(int)((unsigned)file->position+remaining);
        total=(ft_u16)(total+remaining);
        if(native_fs_write_directory_cluster(drive,current,file->buffer)==-1){
            file->position=(int)((unsigned)file->position-remaining);
            return (ft_u16)(total-remaining);
        }
    }
    if((unsigned)file->position>FS_FILE_LANE(file,record.file_size))FS_FILE_LANE(file,record.file_size)=(unsigned)file->position;
    unsigned bytes=native_fs_cluster_bytes;
    unsigned old_index=(ft_u16)((int)old_position/(int)bytes);
    unsigned new_index=(ft_u16)(file->position/(int)bytes);
    if(old_index<new_index){
        unsigned next=(ft_u16)native_fs_next_cluster(drive,file->last_cluster);
        if(next<native_fs_end_cluster)file->last_cluster=(ft_u16)next;
    }
    return total;
}

FT_FN(native_fs_fwrite_core)
unsigned native_fs_fwrite_core(ft_u32 source,unsigned size,unsigned count,ft_fat_file *file)
{
    if(!file){native_fs_fat_errno=FS_FAT_FILE_SLOT_UNAVAILABLE;return 0;}
    int product=(int)(size*count),bytes=native_fs_cluster_bytes;
    unsigned full=(unsigned)(product/bytes),tail=(ft_u16)(product%bytes),written=0;
    for(unsigned i=0;i<full;++i){
        unsigned result=(ft_u16)native_fs_write_file_piece(file,source,native_fs_cluster_bytes);
        source+=result;
        if(!result)goto finish;
        written+=result;
    }
    if(tail)written+=(ft_u16)native_fs_write_file_piece(file,source,tail);
finish:
    file->flags|=FS_STREAM_DIRTY;
    return __udivsi3(written,size);
}

FT_FN(native_fs_fwrite)
unsigned long native_fs_fwrite(const void *source,unsigned long size,unsigned long count,struct u_FAT_FILE *stream)
{
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return ~0u;}
    native_ros_twai_sem(ROS_SEM_FILESYSTEM,ROS_SEM_WAIT_FOREVER);
    unsigned result=native_fs_fwrite_core((ft_u32)source,size,count,(ft_fat_file*)stream);
    native_ros_sig_sem(ROS_SEM_FILESYSTEM);return result;
}
