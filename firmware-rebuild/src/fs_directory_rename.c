/* SPDX-License-Identifier: Apache-2.0
 * Native rename creates the destination, transfers its FAT head and size,
 * then deletes the old name. Rollback and ignored errors remain ordered.
 */
#include "fs_directory_mutation_abi.h"

FT_FN(native_fs_rename_core)
int native_fs_rename_core(ft_u32 old_path,ft_u32 new_path)
{
    if(FT_B(old_path)=='\\' && native_runtime_strlen(old_path)==1)return -1;
    if(FT_B(new_path)=='\\' && native_runtime_strlen(new_path)==1)return -1;
    short old_drive,new_drive;
    native_fs_parse_drive(old_path,&old_drive);
    if(old_drive==-1){native_fs_fat_errno=9;return -1;}
    native_fs_parse_drive(new_path,&new_drive);
    if(new_drive==-1){native_fs_fat_errno=9;return -1;}
    if(old_drive!=new_drive){native_fs_fat_errno=82;return -1;}
    ft_fat_file *old_file=(ft_fat_file*)native_runtime_malloc(80);
    if(!old_file){native_fs_fat_errno=1;return -1;}
    native_runtime_memset((ft_u32)old_file,0,80);
    ft_lfn_cursor where;
    int result=native_fs_find_directory(old_file,old_path,&where,0);
    if(result==-1){native_runtime_free((ft_u32)old_file);native_fs_fat_errno=18;return -1;}
    if(old_file->entry[11]&16u)result=native_fs_mkdir_core(new_path);
    else{
        ft_fat_file *probe=native_fs_fopen_core(new_path,(ft_u32)native_fs_rename_read_mode);
        if(probe){
            native_fs_fclose_core(probe);
            native_runtime_free((ft_u32)old_file);native_fs_fat_errno=81;return -1;
        }
        probe=native_fs_fopen_core(new_path,(ft_u32)native_fs_rename_write_mode);
        if(!probe){native_runtime_free((ft_u32)old_file);return -1;}
        native_fs_fclose_core(probe);
    }
    if(result==-1){native_runtime_free((ft_u32)old_file);native_fs_fat_errno=19;return -1;}
    ft_fat_file *new_file=(ft_fat_file*)native_runtime_malloc(80);
    if(!new_file){native_runtime_free((ft_u32)old_file);native_fs_fat_errno=1;return -1;}
    native_runtime_memset((ft_u32)new_file,0,80);
    result=native_fs_find_directory(new_file,new_path,&where,0);
    if(result==-1){
        native_runtime_free((ft_u32)old_file);native_runtime_free((ft_u32)new_file);
        native_fs_fat_errno=18;return -1;
    }
    ft_u32 directory_buffer=0;
    unsigned saved_parent=0;
    if(new_file->entry[11]&16u){
        directory_buffer=native_runtime_malloc(native_fs_cluster_bytes);
        if(!directory_buffer){
            native_runtime_free((ft_u32)old_file);native_runtime_free((ft_u32)new_file);
            native_fs_fat_errno=1;return -1;
        }
        native_fs_read_directory_cluster(new_drive,FA_H((ft_u32)new_file+30),directory_buffer);
        saved_parent=FA_H(directory_buffer+58u);
    }
    native_fs_set_next_cluster(new_drive,FA_H((ft_u32)new_file+30),0);
    FA_H((ft_u32)new_file+30)=FA_H((ft_u32)old_file+30);
    FA_W((ft_u32)new_file+32)=FA_W((ft_u32)old_file+32);
    native_fs_update_file_entry(new_file);
    FA_H((ft_u32)old_file+30)=native_fs_end_cluster;
    native_fs_update_file_entry(old_file);
    if(old_file->entry[11]&16u){
        result=native_fs_rmdir_core(old_path);
        if(result==-1){
            native_fs_rmdir_core(new_path);
            native_runtime_free((ft_u32)old_file);native_runtime_free((ft_u32)new_file);
            native_fs_fat_errno=21;return -1;
        }
    }else{
        result=native_fs_remove_core(old_path);
        if(result==-1){
            native_fs_remove_core(new_path);
            native_runtime_free((ft_u32)old_file);native_runtime_free((ft_u32)new_file);
            native_fs_fat_errno=18;return -1;
        }
    }
    if(new_file->entry[11]&16u){
        native_fs_read_directory_cluster(new_drive,FA_H((ft_u32)new_file+30),directory_buffer);
        FA_H(directory_buffer+26u)=FA_H((ft_u32)new_file+30);
        FA_H(directory_buffer+58u)=(ft_u16)saved_parent;
        native_fs_write_directory_cluster(new_drive,FA_H((ft_u32)new_file+30),directory_buffer);
        native_runtime_free(directory_buffer);
    }
    native_runtime_free((ft_u32)old_file);native_runtime_free((ft_u32)new_file);return 0;
}
