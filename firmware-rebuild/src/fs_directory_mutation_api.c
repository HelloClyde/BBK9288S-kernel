/* SPDX-License-Identifier: Apache-2.0 - normalized public mutation wrappers. */
#include "native_fs_name_workspace.h"
#include "native_fs_fat_errors.h"
#include "fs_directory_mutation_abi.h"

#define PUBLIC_ONE(name,core) \
FT_FN(name) \
int name(const char *path) \
{ \
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return -1;} \
    ft_u32 normalized=native_runtime_malloc(sizeof(NativeFatNameWorkspace)); \
    if(!normalized){native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;} \
    native_ros_twai_sem(ROS_SEM_FILESYSTEM,ROS_SEM_WAIT_FOREVER); \
    native_fs_path_split_drive((ft_u32)path,normalized); \
    int result=core(normalized); \
    native_runtime_free(normalized); \
    if(native_fs_flush_cache_core()){ \
        native_fs_fat_errno=FS_FAT_FLUSH_FAILED;native_ros_sig_sem(ROS_SEM_FILESYSTEM);return -1; \
    } \
    native_ros_sig_sem(ROS_SEM_FILESYSTEM);return result; \
}

PUBLIC_ONE(native_fs_remove,native_fs_remove_core)
PUBLIC_ONE(native_fs_mkdir,native_fs_mkdir_core)
PUBLIC_ONE(native_fs_rmdir,native_fs_rmdir_core)

FT_FN(native_fs_rename)
int native_fs_rename(const char *old_path,const char *new_path)
{
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return -1;}
    ft_u32 old_normal=native_runtime_malloc(sizeof(NativeFatNameWorkspace));
    if(!old_normal){native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;}
    ft_u32 new_normal=native_runtime_malloc(sizeof(NativeFatNameWorkspace));
    if(!new_normal){native_runtime_free(old_normal);native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;}
    native_ros_twai_sem(ROS_SEM_FILESYSTEM,ROS_SEM_WAIT_FOREVER);
    native_fs_path_split_drive((ft_u32)old_path,old_normal);
    native_fs_path_split_drive((ft_u32)new_path,new_normal);
    int result=native_fs_rename_core(old_normal,new_normal);
    native_runtime_free(old_normal);native_runtime_free(new_normal);
    if(native_fs_flush_cache_core()){
        native_fs_fat_errno=FS_FAT_FLUSH_FAILED;native_ros_sig_sem(ROS_SEM_FILESYSTEM);return -1;
    }
    native_ros_sig_sem(ROS_SEM_FILESYSTEM);return result;
}
