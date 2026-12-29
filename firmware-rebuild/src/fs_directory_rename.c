/* SPDX-License-Identifier: Apache-2.0
 * Native rename creates the destination, transfers its FAT head and size,
 * then deletes the old name. Rollback and ignored errors remain ordered.
 */
#include "native_fs_fat_errors.h"
#include "native_fs_name_workspace.h"
#include "fs_directory_mutation_abi.h"

FT_FN(native_fs_rename_core)
int native_fs_rename_core(ft_u32 old_path,ft_u32 new_path)
{
    if(FT_B(old_path)=='\\' && native_runtime_strlen(old_path)==1)return -1;
    if(FT_B(new_path)=='\\' && native_runtime_strlen(new_path)==1)return -1;
    short old_drive,new_drive;
    native_fs_parse_drive(old_path,&old_drive);
    if(old_drive==-1){native_fs_fat_errno=FS_FAT_INVALID_DRIVE;return -1;}
    native_fs_parse_drive(new_path,&new_drive);
    if(new_drive==-1){native_fs_fat_errno=FS_FAT_INVALID_DRIVE;return -1;}
    if(old_drive!=new_drive){native_fs_fat_errno=FS_FAT_CROSS_DRIVE_RENAME;return -1;}
    ft_fat_file *old_file=(ft_fat_file*)native_runtime_malloc(sizeof(ft_fat_file));
    if(!old_file){native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;}
    native_runtime_memset((ft_u32)old_file,0,sizeof(ft_fat_file));
    ft_lfn_cursor where;
    int result=native_fs_find_directory(old_file,old_path,&where,0);
    if(result==-1){native_runtime_free((ft_u32)old_file);native_fs_fat_errno=FS_FAT_LOOKUP_FAILED;return -1;}
    if(old_file->entry[FS_SHORT(attributes)]&FS_ATTR_DIRECTORY)result=native_fs_mkdir_core(new_path);
    else{
        ft_fat_file *probe=native_fs_fopen_core(new_path,(ft_u32)native_fs_rename_read_mode);
        if(probe){
            native_fs_fclose_core(probe);
            native_runtime_free((ft_u32)old_file);native_fs_fat_errno=FS_FAT_RENAME_DEST_EXISTS;return -1;
        }
        probe=native_fs_fopen_core(new_path,(ft_u32)native_fs_rename_write_mode);
        if(!probe){native_runtime_free((ft_u32)old_file);return -1;}
        native_fs_fclose_core(probe);
    }
    if(result==-1){native_runtime_free((ft_u32)old_file);native_fs_fat_errno=FS_FAT_CREATE_FAILED;return -1;}
    ft_fat_file *new_file=(ft_fat_file*)native_runtime_malloc(sizeof(ft_fat_file));
    if(!new_file){native_runtime_free((ft_u32)old_file);native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;}
    native_runtime_memset((ft_u32)new_file,0,sizeof(ft_fat_file));
    result=native_fs_find_directory(new_file,new_path,&where,0);
    if(result==-1){
        native_runtime_free((ft_u32)old_file);native_runtime_free((ft_u32)new_file);
        native_fs_fat_errno=FS_FAT_LOOKUP_FAILED;return -1;
    }
    ft_u32 directory_buffer=0;
    unsigned saved_parent=0;
    if(new_file->entry[FS_SHORT(attributes)]&FS_ATTR_DIRECTORY){
        directory_buffer=native_runtime_malloc(native_fs_cluster_bytes);
        if(!directory_buffer){
            native_runtime_free((ft_u32)old_file);native_runtime_free((ft_u32)new_file);
            native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;
        }
        native_fs_read_directory_cluster(new_drive,FS_FILE_LANE(new_file,record.first_cluster),directory_buffer);
        saved_parent=FA_H(directory_buffer+FS_PARENT_CLUSTER_OFFSET);
    }
    native_fs_set_next_cluster(new_drive,FS_FILE_LANE(new_file,record.first_cluster),0);
    FS_FILE_LANE(new_file,record.first_cluster)=FS_FILE_LANE(old_file,record.first_cluster);
    FS_FILE_VIEW(new_file).record.file_size=FS_FILE_VIEW(old_file).record.file_size;
    native_fs_update_file_entry(new_file);
    FS_FILE_LANE(old_file,record.first_cluster)=native_fs_end_cluster;
    native_fs_update_file_entry(old_file);
    if(old_file->entry[FS_SHORT(attributes)]&FS_ATTR_DIRECTORY){
        result=native_fs_rmdir_core(old_path);
        if(result==-1){
            native_fs_rmdir_core(new_path);
            native_runtime_free((ft_u32)old_file);native_runtime_free((ft_u32)new_file);
            native_fs_fat_errno=FS_FAT_DIRECTORY_OPERATION_FAILED;return -1;
        }
    }else{
        result=native_fs_remove_core(old_path);
        if(result==-1){
            native_fs_remove_core(new_path);
            native_runtime_free((ft_u32)old_file);native_runtime_free((ft_u32)new_file);
            native_fs_fat_errno=FS_FAT_LOOKUP_FAILED;return -1;
        }
    }
    if(new_file->entry[FS_SHORT(attributes)]&FS_ATTR_DIRECTORY){
        native_fs_read_directory_cluster(new_drive,FS_FILE_LANE(new_file,record.first_cluster),directory_buffer);
        FA_H(directory_buffer+FS_SHORT(first_cluster))=FS_FILE_LANE(new_file,record.first_cluster);
        FA_H(directory_buffer+FS_PARENT_CLUSTER_OFFSET)=(ft_u16)saved_parent;
        native_fs_write_directory_cluster(new_drive,FS_FILE_LANE(new_file,record.first_cluster),directory_buffer);
        native_runtime_free(directory_buffer);
    }
    native_runtime_free((ft_u32)old_file);native_runtime_free((ft_u32)new_file);return 0;
}
