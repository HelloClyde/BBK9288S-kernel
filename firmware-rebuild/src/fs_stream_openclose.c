/* SPDX-License-Identifier: Apache-2.0 - original handle/mode/lifetime policy. */
#include "fs_mutation_abi.h"

FT_FN(native_fs_fopen_core)
ft_fat_file *native_fs_fopen_core(ft_u32 path,ft_u32 mode)
{
    if(!FT_B(path))return 0;
    int slot=native_fs_find_free_file_slot();
    if(slot==-1){native_fs_fat_errno=17;return 0;}
    unsigned flags;
    if(FT_B(mode)=='r')flags=0;
    else if(FT_B(mode)=='a')flags=13;
    else if(FT_B(mode)=='w')flags=25;
    else return 0;
    ++mode;
    unsigned keep=1;
    while(FT_B(mode) && keep){
        unsigned ch=FT_B(mode++);
        if(ch=='+'){
            if(flags&2u)keep=0;
            else{flags|=2u;flags&=0xffffffeeu;}
        }else if(ch=='b' || ch=='t'){
            if(flags&0xc0u)keep=0;
            else flags|=ch=='b'?0x80u:0x40u;
        }else if(ch=='f'){
            if(!(flags&3u))flags|=0x100u;
        }else keep=0;
    }
    flags=(flags|0x80u)&0xffffffbfu;
    ft_fat_file *file=(ft_fat_file*)native_runtime_malloc(80);
    if(!file){native_fs_fat_errno=1;return 0;}
    native_runtime_memset((ft_u32)file,0,80);
    ft_u32 temporary=native_runtime_malloc(522);
    if(!temporary){native_fs_fat_errno=1;native_runtime_free((ft_u32)file);return 0;}
    native_fs_path_split_drive(path,temporary);
    ft_lfn_cursor cursor;
    int found=native_fs_find_directory(file,temporary,&cursor,(flags&8u)?1:0);
    if(found==-1){
        if(!(flags&8u)){
            native_runtime_free((ft_u32)file);native_runtime_free(temporary);
            native_fs_fat_errno=18;return 0;
        }
        int created=native_fs_create_entry(file,temporary,&cursor,32);
        file->position=0;file->last_cluster=0;
        if(created==-1){
            native_runtime_free((ft_u32)file);native_runtime_free(temporary);
            native_fs_fat_errno=19;return 0;
        }
    }else{
        if(file->entry[11]&16u){
            native_runtime_free((ft_u32)file);native_runtime_free(temporary);
            native_fs_fat_errno=18;return 0;
        }
        file->position=0;
        if(flags&16u){
            FA_W((ft_u32)file+32)=0;
            native_fs_release_cluster_chain(file->drive,FA_H((ft_u32)file+30));
            FA_H((ft_u32)file+30)=0;
            native_fs_update_file_entry(file);
        }else if(flags&4u)file->position=FA_W((ft_u32)file+32);
    }
    file->buffer=native_runtime_malloc(native_fs_cluster_bytes);
    if(!file->buffer){
        native_runtime_free((ft_u32)file);native_runtime_free(temporary);
        native_fs_fat_errno=1;return 0;
    }
    file->flags=(ft_u16)flags;file->last_cluster=0;file->handle=slot;
    file->current_cluster=FA_H((ft_u32)file+30);file->empty=1;
    if(flags&0x100u){
        unsigned bytes=native_fs_cluster_bytes;
        unsigned count=(FA_W((ft_u32)file+32)+bytes-1u)/bytes;
        if(count){
            file->cluster_list=native_runtime_malloc(count*2u);
            if(!file->cluster_list){
                native_runtime_free(file->buffer);native_runtime_free((ft_u32)file);native_runtime_free(temporary);
                native_fs_fat_errno=1;return 0;
            }
            unsigned cluster=FA_H((ft_u32)file+30);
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
    if(!native_fs_initialized){native_fs_fat_errno=16;return 0;}
    native_ros_twai_sem(1,-1);
    ft_fat_file *file=native_fs_fopen_core((ft_u32)path,(ft_u32)mode);
    native_ros_sig_sem(1);return (struct u_FAT_FILE*)file;
}

FT_FN(native_fs_fclose_core)
int native_fs_fclose_core(ft_fat_file *file)
{
    native_fs_fat_errno=0;
    unsigned slot;
    for(slot=0;slot<100;++slot)if(native_fs_file_table[slot]==(ft_u32)file){native_fs_file_table[slot]=0;break;}
    if(slot==100)return -1;
    if(file->flags&0x4000u)native_fs_update_file_entry(file);
    if(file->cluster_list)native_runtime_free(file->cluster_list);
    if(file->buffer)native_runtime_free(file->buffer);
    native_runtime_free((ft_u32)file);
    if(native_fs_flush_cache_core()){native_fs_fat_errno=208;return -1;}
    return 0;
}

FT_FN(native_fs_fclose)
int native_fs_fclose(struct u_FAT_FILE *file)
{
    if(!native_fs_initialized){native_fs_fat_errno=16;return -1;}
    native_ros_twai_sem(1,-1);
    int result=native_fs_fclose_core((ft_fat_file*)file);
    native_ros_sig_sem(1);return result;
}

FT_FN(native_fs_update)
int native_fs_update(struct u_FAT_FILE *stream)
{
    if(!native_fs_initialized){native_fs_fat_errno=16;return -1;}
    ft_fat_file *file=(ft_fat_file*)stream;
    if(!(file->flags&0x4000u))return 0;
    native_ros_twai_sem(1,-1);
    int result=native_fs_update_file_entry(file);
    native_ros_sig_sem(1);return result;
}
