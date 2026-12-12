/* SPDX-License-Identifier: Apache-2.0 - normalized public mutation wrappers. */
#include "fs_directory_mutation_abi.h"

#define PUBLIC_ONE(name,core) \
FT_FN(name) \
int name(const char *path) \
{ \
    if(!native_fs_initialized){native_fs_fat_errno=16;return -1;} \
    ft_u32 normalized=native_runtime_malloc(522); \
    if(!normalized){native_fs_fat_errno=1;return -1;} \
    native_ros_twai_sem(1,-1); \
    native_fs_path_split_drive((ft_u32)path,normalized); \
    int result=core(normalized); \
    native_runtime_free(normalized); \
    if(native_fs_flush_cache_core()){ \
        native_fs_fat_errno=208;native_ros_sig_sem(1);return -1; \
    } \
    native_ros_sig_sem(1);return result; \
}

PUBLIC_ONE(native_fs_remove,native_fs_remove_core)
PUBLIC_ONE(native_fs_mkdir,native_fs_mkdir_core)
PUBLIC_ONE(native_fs_rmdir,native_fs_rmdir_core)

FT_FN(native_fs_rename)
int native_fs_rename(const char *old_path,const char *new_path)
{
    if(!native_fs_initialized){native_fs_fat_errno=16;return -1;}
    ft_u32 old_normal=native_runtime_malloc(522);
    if(!old_normal){native_fs_fat_errno=1;return -1;}
    ft_u32 new_normal=native_runtime_malloc(522);
    if(!new_normal){native_runtime_free(old_normal);native_fs_fat_errno=1;return -1;}
    native_ros_twai_sem(1,-1);
    native_fs_path_split_drive((ft_u32)old_path,old_normal);
    native_fs_path_split_drive((ft_u32)new_path,new_normal);
    int result=native_fs_rename_core(old_normal,new_normal);
    native_runtime_free(old_normal);native_runtime_free(new_normal);
    if(native_fs_flush_cache_core()){
        native_fs_fat_errno=208;native_ros_sig_sem(1);return -1;
    }
    native_ros_sig_sem(1);return result;
}
