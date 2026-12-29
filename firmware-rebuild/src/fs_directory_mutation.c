/* SPDX-License-Identifier: Apache-2.0 - native remove/mkdir/rmdir policy. */
#include "native_fs_fat_errors.h"
#include "native_fs_fat_names.h"
#include "fs_directory_mutation_abi.h"

static void release_file_first(ft_fat_file *file,ft_u32 root_buffer,ft_u32 cluster_buffer)
{
    native_runtime_free((ft_u32)file);
    native_runtime_free(root_buffer);
    native_runtime_free(cluster_buffer);
}

static void release_root_first(ft_fat_file *file,ft_u32 root_buffer,ft_u32 cluster_buffer)
{
    native_runtime_free(root_buffer);
    native_runtime_free(cluster_buffer);
    native_runtime_free((ft_u32)file);
}

FT_FN(native_fs_remove_core)
int native_fs_remove_core(ft_u32 path)
{
    short drive;native_fs_parse_drive(path,&drive);
    if(drive==-1){native_fs_fat_errno=FS_FAT_INVALID_DRIVE;return -1;}
    ft_u32 root_buffer=native_runtime_malloc(FS_DIRECTORY_SECTOR_BYTES);
    if(!root_buffer){native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;}
    ft_u32 cluster_buffer=native_runtime_malloc(native_fs_cluster_bytes);
    if(!cluster_buffer){native_runtime_free(root_buffer);native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;}
    ft_fat_file *file=(ft_fat_file*)native_runtime_malloc(sizeof(ft_fat_file));
    if(!file){
        native_runtime_free(root_buffer);native_runtime_free(cluster_buffer);
        native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;
    }
    native_runtime_memset((ft_u32)file,0,sizeof(ft_fat_file));
    ft_lfn_cursor where;
    int found=native_fs_find_directory(file,path,&where,0);
    if(found!=-1)file->device=0;
    if(found==-1 || (file->entry[FS_SHORT(attributes)]&FS_ATTR_DIRECTORY)){
        release_file_first(file,root_buffer,cluster_buffer);
        native_fs_fat_errno=FS_FAT_LOOKUP_FAILED;return -1;
    }
    if(native_fs_cluster_is_open(file)==1){
        release_file_first(file,root_buffer,cluster_buffer);return -1;
    }
    if(!file->subdirectory_cluster){
        native_fs_read_directory_sector(drive,file->root_sector,root_buffer);
        if((short)native_fs_name_needs_lfn(path)==1 && where.previous>=native_fs_first_root_sector){
            if((short)native_fs_delete_lfn_entries(drive,1,&where,root_buffer)!=1){
                release_file_first(file,root_buffer,cluster_buffer);return -1;
            }
        }else{
            FT_OUT(root_buffer+file->nth_entry*(unsigned)FS_ENTRY_BYTES)=FS_FAT_DELETED;
            native_fs_write_directory_sector(drive,file->root_sector,root_buffer);
        }
    }else{
        if((short)native_fs_name_needs_lfn(path)==1 &&
           native_fs_cluster_to_sector(0,(ft_u16)where.previous)>=native_fs_first_root_sector){
            if((short)native_fs_delete_lfn_entries(drive,0,&where,cluster_buffer)!=1){
                release_file_first(file,root_buffer,cluster_buffer);return -1;
            }
        }else{
            native_fs_mark_directory_entry_deleted(drive,file->subdirectory_cluster,file->nth_in_cluster,cluster_buffer);
            native_fs_prune_empty_directory_cluster(drive,file->subdirectory_cluster);
        }
    }
    native_fs_release_cluster_chain(drive,FS_FILE_VIEW(file).record.first_cluster);
    release_file_first(file,root_buffer,cluster_buffer);return 0;
}

FT_FN(native_fs_mkdir_core)
int native_fs_mkdir_core(ft_u32 path)
{
    ft_fat_file *file=(ft_fat_file*)native_runtime_malloc(sizeof(ft_fat_file));
    if(!file){native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;}
    native_runtime_memset((ft_u32)file,0,sizeof(ft_fat_file));
    ft_lfn_cursor where;
    if(native_fs_find_directory(file,path,&where,1)==-1){
        int result=native_fs_create_entry(file,path,&where,FS_ATTR_DIRECTORY);
        native_runtime_free((ft_u32)file);return result;
    }
    native_runtime_free((ft_u32)file);native_fs_fat_errno=FS_FAT_DIRECTORY_EXISTS;return -1;
}

FT_FN(native_fs_rmdir_core)
int native_fs_rmdir_core(ft_u32 path)
{
    short drive;native_fs_parse_drive(path,&drive);
    if(drive==-1){native_fs_fat_errno=FS_FAT_INVALID_DRIVE;return -1;}
    ft_u32 root_buffer=native_runtime_malloc(FS_DIRECTORY_SECTOR_BYTES);
    if(!root_buffer){native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;}
    ft_u32 cluster_buffer=native_runtime_malloc(native_fs_cluster_bytes);
    if(!cluster_buffer){native_runtime_free(root_buffer);native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;}
    ft_fat_file *file=(ft_fat_file*)native_runtime_malloc(sizeof(ft_fat_file));
    if(!file){
        native_fs_fat_errno=FS_FAT_NO_MEMORY;
        native_runtime_free(root_buffer);native_runtime_free(cluster_buffer);return -1;
    }
    native_runtime_memset((ft_u32)file,0,sizeof(ft_fat_file));
    ft_lfn_cursor where;
    if(native_fs_find_directory(file,path,&where,0)==-1){
        release_file_first(file,root_buffer,cluster_buffer);native_fs_fat_errno=FS_FAT_LOOKUP_FAILED;return -1;
    }
    if(!(file->entry[FS_SHORT(attributes)]&FS_ATTR_DIRECTORY)){
        native_fs_fat_errno=FS_FAT_DIRECTORY_NOT_REMOVABLE;release_root_first(file,root_buffer,cluster_buffer);return -1;
    }
    if(!file->subdirectory_cluster){
        native_fs_read_directory_sector(drive,file->root_sector,root_buffer);
        if(!native_fs_directory_chain_empty(drive,FS_FILE_VIEW(file).record.first_cluster,cluster_buffer)){
            native_fs_fat_errno=FS_FAT_DIRECTORY_NOT_REMOVABLE;release_root_first(file,root_buffer,cluster_buffer);return -1;
        }
        if((short)native_fs_name_needs_lfn(path)==1 && where.previous>=native_fs_first_root_sector){
            if((short)native_fs_delete_lfn_entries(drive,1,&where,root_buffer)!=1){
                release_root_first(file,root_buffer,cluster_buffer);return -1;
            }
        }else{
            FT_OUT(root_buffer+file->nth_entry*(unsigned)FS_ENTRY_BYTES)=FS_FAT_DELETED;
            native_fs_write_directory_sector(drive,file->root_sector,root_buffer);
        }
        native_fs_release_cluster_chain(drive,FS_FILE_VIEW(file).record.first_cluster);
        release_root_first(file,root_buffer,cluster_buffer);return 0;
    }
    if(!native_fs_directory_chain_empty(drive,FS_FILE_VIEW(file).record.first_cluster,cluster_buffer)){
        native_fs_fat_errno=FS_FAT_DIRECTORY_NOT_REMOVABLE;release_file_first(file,root_buffer,cluster_buffer);return -1;
    }
    if((short)native_fs_name_needs_lfn(path)==1 &&
       native_fs_cluster_to_sector(0,(ft_u16)where.previous)>=native_fs_first_root_sector){
        if((short)native_fs_delete_lfn_entries(drive,0,&where,cluster_buffer)!=1){
            release_file_first(file,root_buffer,cluster_buffer);return -1;
        }
    }else{
        native_fs_mark_directory_entry_deleted(drive,file->subdirectory_cluster,file->nth_in_cluster,cluster_buffer);
        native_fs_prune_empty_directory_cluster(drive,file->subdirectory_cluster);
    }
    native_fs_release_cluster_chain(drive,FS_FILE_VIEW(file).record.first_cluster);
    release_file_first(file,root_buffer,cluster_buffer);return 0;
}
