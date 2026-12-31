/* SPDX-License-Identifier: Apache-2.0 - original handle/mode/lifetime policy. */
#include "native_fs_name_workspace.h"
#include "native_fs_fat_errors.h"
#include "native_fs_stream_flags.h"
#include "fs_mutation_abi.h"

FT_FN(native_fs_fopen_core)
ft_fat_file *native_fs_fopen_core(ft_u32 path,ft_u32 mode)
{
    if(!FT_B(path))return 0;
    int slot=native_fs_find_free_file_slot();
    if(slot==-1){native_fs_fat_errno=FS_FAT_FILE_SLOT_UNAVAILABLE;return 0;}
    unsigned flags;
    if(FT_B(mode)=='r')flags=FS_STREAM_READ_ONLY;
    else if(FT_B(mode)=='a')flags=FS_STREAM_WRITE_ONLY|FS_STREAM_CREATE|FS_STREAM_APPEND;
    else if(FT_B(mode)=='w')flags=FS_STREAM_WRITE_ONLY|FS_STREAM_CREATE|FS_STREAM_TRUNCATE;
    else return 0;
    ++mode;
    unsigned keep=1;
    while(FT_B(mode) && keep){
        unsigned ch=FT_B(mode++);
        if(ch=='+'){
            if(flags&FS_STREAM_UPDATE)keep=0;
            else{
                /* Original w+ keeps CREATE and removes TRUNCATE. */
                flags|=FS_STREAM_UPDATE;
                flags&=~(unsigned)(FS_STREAM_WRITE_ONLY|FS_STREAM_TRUNCATE);
            }
        }else if(ch=='b' || ch=='t'){
            if(flags&FS_STREAM_ENCODING)keep=0;
            else flags|=ch=='b'?FS_STREAM_BINARY:FS_STREAM_TEXT;
        }else if(ch=='f'){
            if(!(flags&FS_STREAM_ACCESS))flags|=FS_STREAM_CLUSTER_LIST;
        }else keep=0;
    }
    /* Both b and t are parsed, then the firmware forces binary mode. */
    flags=(flags|FS_STREAM_BINARY)&~(unsigned)FS_STREAM_TEXT;
    ft_fat_file *file=(ft_fat_file*)native_runtime_malloc(sizeof(ft_fat_file));
    if(!file){native_fs_fat_errno=FS_FAT_NO_MEMORY;return 0;}
    native_runtime_memset((ft_u32)file,0,sizeof(ft_fat_file));
    ft_u32 temporary=native_runtime_malloc(sizeof(NativeFatNameWorkspace));
    if(!temporary){native_fs_fat_errno=FS_FAT_NO_MEMORY;native_runtime_free((ft_u32)file);return 0;}
    native_fs_path_split_drive(path,temporary);
    ft_lfn_cursor cursor;
    int found=native_fs_find_directory(file,temporary,&cursor,(flags&FS_STREAM_CREATE)?1:0);
    if(found==-1){
        if(!(flags&FS_STREAM_CREATE)){
            native_runtime_free((ft_u32)file);native_runtime_free(temporary);
            native_fs_fat_errno=FS_FAT_LOOKUP_FAILED;return 0;
        }
        int created=native_fs_create_entry(file,temporary,&cursor,FS_ATTR_ARCHIVE);
        file->position=0;file->last_cluster=0;
        if(created==-1){
            native_runtime_free((ft_u32)file);native_runtime_free(temporary);
            native_fs_fat_errno=FS_FAT_CREATE_FAILED;return 0;
        }
    }else{
        if(file->entry[FS_SHORT(attributes)]&FS_ATTR_DIRECTORY){
            native_runtime_free((ft_u32)file);native_runtime_free(temporary);
            native_fs_fat_errno=FS_FAT_LOOKUP_FAILED;return 0;
        }
        file->position=0;
        if(flags&FS_STREAM_TRUNCATE){
            FS_FILE_VIEW(file).record.file_size=0;
            native_fs_release_cluster_chain(file->drive,FS_FILE_VIEW(file).record.first_cluster);
            FS_FILE_VIEW(file).record.first_cluster=0;
            native_fs_update_file_entry(file);
        }else if(flags&FS_STREAM_APPEND)file->position=FS_FILE_VIEW(file).record.file_size;
    }
    file->buffer=native_runtime_malloc(native_fs_cluster_bytes);
    if(!file->buffer){
        native_runtime_free((ft_u32)file);native_runtime_free(temporary);
        native_fs_fat_errno=FS_FAT_NO_MEMORY;return 0;
    }
    file->flags=(ft_u16)flags;file->last_cluster=0;file->handle=slot;
    file->current_cluster=FS_FILE_VIEW(file).record.first_cluster;file->empty=1;
    if(flags&FS_STREAM_CLUSTER_LIST){
        unsigned bytes=native_fs_cluster_bytes;
        unsigned count=(FS_FILE_VIEW(file).record.file_size+bytes-1u)/bytes;
        if(count){
            file->cluster_list=native_runtime_malloc(count*2u);
            if(!file->cluster_list){
                native_runtime_free(file->buffer);native_runtime_free((ft_u32)file);native_runtime_free(temporary);
                native_fs_fat_errno=FS_FAT_NO_MEMORY;return 0;
            }
            unsigned cluster=FS_FILE_VIEW(file).record.first_cluster;
            ft_u32 output=file->cluster_list;
            for(;;){
                FA_H(output)=(ft_u16)cluster;output+=2;
                if(!--count)break;
                cluster=(ft_u16)native_fs_next_cluster(0,cluster);
            }
        }
    }
    native_fs_file_table[slot]=(ft_u32)file;
    native_runtime_free(temporary);return file;
}

FT_FN(native_fs_fopen)
struct u_FAT_FILE *native_fs_fopen(const char *path,const char *mode)
{
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return 0;}
    native_ros_twai_sem(ROS_SEM_FILESYSTEM,ROS_SEM_WAIT_FOREVER);
    ft_fat_file *file=native_fs_fopen_core((ft_u32)path,(ft_u32)mode);
    native_ros_sig_sem(ROS_SEM_FILESYSTEM);return (struct u_FAT_FILE*)file;
}

FT_FN(native_fs_fclose_core)
int native_fs_fclose_core(ft_fat_file *file)
{
    native_fs_fat_errno=FS_FAT_OK;
    unsigned slot;
    for(slot=0;slot<FS_OPEN_SLOTS;++slot)if(native_fs_file_table[slot]==(ft_u32)file){native_fs_file_table[slot]=0;break;}
    if(slot==FS_OPEN_SLOTS)return -1;
    if(file->flags&FS_STREAM_DIRTY)native_fs_update_file_entry(file);
    if(file->cluster_list)native_runtime_free(file->cluster_list);
    if(file->buffer)native_runtime_free(file->buffer);
    native_runtime_free((ft_u32)file);
    if(native_fs_flush_cache_core()){native_fs_fat_errno=FS_FAT_FLUSH_FAILED;return -1;}
    return 0;
}

FT_FN(native_fs_fclose)
int native_fs_fclose(struct u_FAT_FILE *file)
{
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return -1;}
    native_ros_twai_sem(ROS_SEM_FILESYSTEM,ROS_SEM_WAIT_FOREVER);
    int result=native_fs_fclose_core((ft_fat_file*)file);
    native_ros_sig_sem(ROS_SEM_FILESYSTEM);return result;
}

FT_FN(native_fs_update)
int native_fs_update(struct u_FAT_FILE *stream)
{
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return -1;}
    ft_fat_file *file=(ft_fat_file*)stream;
    if(!(file->flags&FS_STREAM_DIRTY))return 0;
    native_ros_twai_sem(ROS_SEM_FILESYSTEM,ROS_SEM_WAIT_FOREVER);
    int result=native_fs_update_file_entry(file);
    native_ros_sig_sem(ROS_SEM_FILESYSTEM);return result;
}
