/* SPDX-License-Identifier: Apache-2.0 - fixed-volume queries and count policy. */
#include "native_fs_fat_errors.h"
#include "fs_read_queries_abi.h"
FT_FN(native_fs_get_free)
int native_fs_get_free(unsigned char drive,struct diskfree_t *output)
{
    (void)drive;
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return -1;}
    native_ros_twai_sem(ROS_SEM_FILESYSTEM,ROS_SEM_WAIT_FOREVER);native_fs_fat_errno=FS_FAT_OK;
    ft_u16 count=0,end=(ft_u16)(native_fs_cluster_count+2u);
    for(ft_u16 cluster=2;cluster<end;cluster=(ft_u16)(cluster+1u))
        if(!(ft_u16)native_fs_next_cluster(0,cluster))count=(ft_u16)(count+1u);
    volatile struct diskfree_t *out=output;
    out->avail_clusters=count;out->bytes_per_sector=512;
    out->sectors_per_cluster=native_fs_sectors_per_cluster;
    out->total_clusters=native_fs_cluster_count;
    native_ros_sig_sem(ROS_SEM_FILESYSTEM);return 0;
}

FT_FN(native_fs_getfn)
int native_fs_getfn(const char *path,unsigned long *count)
{
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return -1;}
    ft_u32 source=(ft_u32)path;
    ft_u32 pattern=native_runtime_malloc(native_runtime_strlen(source)+5u);
    if(!pattern)return -1;
    native_runtime_strcpy(pattern,source);
    unsigned length=native_runtime_strlen(source);
    ft_u32 suffix=(FT_B(pattern+length-1u)=='\\')?(ft_u32)native_fs_count_wildcard:(ft_u32)native_fs_count_slash_wildcard;
    native_runtime_strcat(pattern,suffix);
    *count=0;
    struct ffblk entry;entry.ff_reserved=0;
    if(!native_fs_findfirst((const char*)pattern,6,&entry)){
        do{++*count;}while(!native_fs_findnext(&entry));
    }
    native_fs_findclose(&entry);native_runtime_free(pattern);return 0;
}
