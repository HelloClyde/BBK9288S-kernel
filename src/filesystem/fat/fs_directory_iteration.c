/* SPDX-License-Identifier: Apache-2.0 - native continuation and handle close. */
#include "native_fs_fat_errors.h"
#include "native_fs_name_workspace.h"
#include "fs_enumeration_abi.h"
static int accepted(ft_u32 entry,unsigned allowed)
{
    unsigned first=FT_B(entry);if(first==FS_FAT_DELETED || first=='.')return 0;
    unsigned attr=FT_B(entry+FS_SHORT(attributes));
    if((attr&FS_LFN_ATTRIBUTES)==FS_LFN_ATTRIBUTES || (allowed&attr)!=attr)return 0;
    return !(allowed&FS_ATTR_DIRECTORY) || (attr&FS_ATTR_DIRECTORY);
}
static int match_name(int drive,int root,ft_lfn_cursor *cursor,ft_u32 entry,ft_u32 name,volatile ft_directory_iterator *iterator)
{
    if(FT_B(entry)==FS_SHORT_E5_ESCAPE)FT_OUT(entry)=FS_FAT_DELETED;
    int wide=(short)native_fs_lfn_materialize(drive,root,cursor,entry,name);
    if(wide==1 && native_fs_name_match((const ft_u8*)iterator->pattern,(const void*)name,1)!=1)wide=-1;
    if(wide<=0){
        native_fs_short_name_to_text((const ft_u8*)entry,(ft_u8*)name);
        wide=native_fs_name_match((const ft_u8*)iterator->pattern,(const void*)name,0)==1?0:-1;
    }
    return wide;
}
static void publish(struct ffblk *raw,volatile ft_directory_iterator *iterator,ft_u32 entry,ft_u32 name,unsigned wide)
{
    volatile struct ffblk *output=raw;
    ft_u8 decoded[FS_ENTRY_BYTES];native_fs_decode_directory_entry(entry,(ft_u32)decoded);
    output->ff_StartLump=*(const ft_u16*)(decoded+FS_SHORT(first_cluster));
    output->ff_attrib=decoded[FS_SHORT(attributes)];output->ff_ftime=*(const ft_u16*)(decoded+FS_SHORT(write_time));
    output->ff_fdate=*(const ft_u16*)(decoded+FS_SHORT(write_date));output->ff_fsize=*(const ft_u32*)(decoded+FS_SHORT(file_size));
    output->ff_reserved=(long)(ft_u32)iterator;output->ff_drive=0;
    native_fs_name_to_oem((const void*)name,(ft_u8*)output->ff_name,wide);
}
FT_FN(native_fs_findnext_core)
int native_fs_findnext_core(struct ffblk *output)
{
    volatile ft_directory_iterator *iterator=(volatile ft_directory_iterator*)(ft_u32)output->ff_reserved;
    int drive=iterator->drive,index=(short)iterator->index;
    unsigned cluster=iterator->cluster;
    ft_u32 name=native_runtime_malloc(sizeof(NativeFatNameWorkspace));
    if(!name)goto no_memory_name;
    native_runtime_memset(name,0,sizeof(NativeFatNameWorkspace));
    if(!cluster){
        ft_u32 buffer=native_runtime_malloc(FS_DIRECTORY_SECTOR_BYTES);
        if(!buffer){native_runtime_free(name);goto no_memory_name;}
        unsigned sector=(ft_u16)(index/FS_DIRECTORY_ENTRIES_PER_SECTOR)-1u;int within=index%FS_DIRECTORY_ENTRIES_PER_SECTOR;
        for(;;){
            ++sector;if(sector==native_fs_root_sectors)break;
            native_fs_read_directory_sector(drive,native_fs_first_root_sector+sector,buffer);
            unsigned offset=(ft_u32)(within+1)*FS_ENTRY_BYTES;within=-1;
            while((int)offset<FS_DIRECTORY_SECTOR_BYTES){
                ft_u32 entry=buffer+offset;
                if(!FT_B(entry))goto root_exhausted;
                if(accepted(entry,iterator->attributes)){
                    ft_lfn_cursor cursor={native_fs_first_root_sector+sector,offset,
                        sector?native_fs_first_root_sector+sector-1:0,0};
                    int wide=match_name(drive,1,&cursor,entry,name,iterator);
                    if(wide!=-1){
                        iterator->index=(int)(sector*FS_DIRECTORY_SECTOR_BYTES+offset)/FS_ENTRY_BYTES;
                        publish(output,iterator,entry,name,wide==1);
                        native_runtime_free(buffer);native_runtime_free(name);return 0;
                    }
                }
                offset+=FS_ENTRY_BYTES;
            }
        }
root_exhausted:
        native_runtime_free(buffer);native_runtime_free(name);
    }else{
        unsigned bytes=native_fs_cluster_bytes;
        ft_u32 buffer=native_runtime_malloc(bytes);
        if(!buffer){native_runtime_free(name);goto no_memory_name;}
        unsigned previous=0;
        while(cluster<native_boot_ram_storage.end_marker[native_fs_fat_kind]){
            native_fs_read_directory_cluster(drive,cluster,buffer);
            unsigned offset=(ft_u32)(index+1)*FS_ENTRY_BYTES;
            while((int)offset<(int)bytes){
                ft_u32 entry=buffer+offset;
                if(!FT_B(entry))goto cluster_exhausted;
                if(accepted(entry,iterator->attributes)){
                    ft_lfn_cursor cursor={cluster,offset,previous,0};
                    int wide=match_name(drive,0,&cursor,entry,name,iterator);
                    if(wide!=-1){
                        iterator->index=(int)offset/FS_ENTRY_BYTES;iterator->cluster_word=cluster;
                        publish(output,iterator,entry,name,wide==1);
                        native_runtime_free(buffer);native_runtime_free(name);return 0;
                    }
                }
                offset+=FS_ENTRY_BYTES;
            }
            previous=cluster;cluster=(ft_u16)native_fs_next_cluster(drive,cluster);index=-1;
        }
cluster_exhausted:
        native_runtime_free(buffer);native_runtime_free(name);
    }
    native_fs_fat_errno=FS_FAT_LOOKUP_FAILED;return -1;
no_memory_name:
    native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;
}
FT_FN(native_fs_findnext_checked)
int native_fs_findnext_checked(struct ffblk *output)
{
    native_fs_fat_errno=FS_FAT_OK;
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return -1;}
    if(!output->ff_reserved){native_fs_fat_errno=FS_FAT_LOOKUP_FAILED;return -1;}
    return native_fs_findnext_core(output);
}
FT_FN(native_fs_findclose_core)
int native_fs_findclose_core(struct ffblk *output)
{
    native_fs_fat_errno=FS_FAT_OK;
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return -1;}
    ft_u32 handle=(ft_u32)output->ff_reserved;
    if(!handle){native_fs_fat_errno=FS_FAT_LOOKUP_FAILED;return -1;}
    native_runtime_free(handle);output->ff_reserved=0;return 0;
}
FT_FN(native_fs_findnext)
int native_fs_findnext(struct ffblk *output)
{
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return -1;}
    native_ros_twai_sem(ROS_SEM_FILESYSTEM,ROS_SEM_WAIT_FOREVER);int result=native_fs_findnext_checked(output);native_ros_sig_sem(ROS_SEM_FILESYSTEM);return result;
}
FT_FN(native_fs_findclose)
int native_fs_findclose(struct ffblk *output)
{
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return -1;}
    native_ros_twai_sem(ROS_SEM_FILESYSTEM,ROS_SEM_WAIT_FOREVER);int result=native_fs_findclose_core(output);native_ros_sig_sem(ROS_SEM_FILESYSTEM);return result;
}
