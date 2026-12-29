/* SPDX-License-Identifier: Apache-2.0 - native complete FindFirst policy. */
#include "native_fs_fat_errors.h"
#include "native_fs_name_workspace.h"
#include "fs_first_abi.h"
_Static_assert(FS_FILE_ENTRY(first_cluster)==30,
               "FAT handle entry starts after the device and padding");
_Static_assert(sizeof(((struct ffblk *)0)->ff_name)==FS_NAME_DATA_BYTES,
               "SDK file name payload");
static int first_allowed(ft_u32 entry,unsigned *attributes)
{
    unsigned c=FT_B(entry);if(c==FS_FAT_DELETED || c=='.')return 0;
    unsigned attr=FT_B(entry+FS_SHORT(attributes));if((attr&FS_LFN_ATTRIBUTES)==FS_LFN_ATTRIBUTES)return 0;
    *attributes|=FS_ATTR_READ_ONLY|FS_ATTR_ARCHIVE;
    if((attr&*attributes)!=attr)return 0;
    return (int)*attributes<0 || !(*attributes&FS_ATTR_DIRECTORY) || (attr&FS_ATTR_DIRECTORY);
}
static int first_match(int drive,int root,volatile ft_lfn_cursor *where,ft_u32 entry,ft_u32 name,ft_u32 pattern)
{
    if(FT_B(entry)==FS_SHORT_E5_ESCAPE)FT_OUT(entry)=FS_FAT_DELETED;
    int wide=(short)native_fs_lfn_materialize(drive,root,where,entry,name);
    if(wide==1 && native_fs_name_match((const ft_u8*)pattern,(const void*)name,1)!=1)wide=-1;
    if(wide<=0){
        native_fs_short_name_to_text((const ft_u8*)entry,(ft_u8*)name);
        wide=native_fs_name_match((const ft_u8*)pattern,(const void*)name,0)==1?0:-1;
    }
    return wide;
}
static void first_publish(volatile struct ffblk *output,ft_u32 entry,ft_u32 name,int wide)
{
    ft_u8 decoded[FS_ENTRY_BYTES];native_fs_decode_directory_entry(entry,(ft_u32)decoded);
    output->ff_StartLump=*(const ft_u16*)(decoded+FS_SHORT(first_cluster));output->ff_attrib=decoded[FS_SHORT(attributes)];
    output->ff_ftime=*(const ft_u16*)(decoded+FS_SHORT(write_time));output->ff_fdate=*(const ft_u16*)(decoded+FS_SHORT(write_date));
    output->ff_fsize=*(const ft_u32*)(decoded+FS_SHORT(file_size));output->ff_drive=0;
    native_fs_name_to_oem((const void*)name,(ft_u8*)output->ff_name,wide==1);
}
static ft_u32 new_iterator(short drive,unsigned attributes,unsigned index,unsigned cluster,ft_u32 pattern)
{
    ft_u32 allocation=native_runtime_malloc(FS_ITERATOR_BYTES);if(!allocation)return 0;
    native_runtime_memset(allocation,0,FS_ITERATOR_BYTES);
    volatile ft_directory_iterator *iterator=(volatile ft_directory_iterator*)allocation;
    iterator->drive=drive;iterator->attributes=attributes;iterator->index=index;
    iterator->cluster_word=cluster;
    native_fs_name_to_oem((const void*)pattern,(ft_u8*)iterator->pattern,0);return allocation;
}
FT_FN(native_fs_findfirst_core)
int native_fs_findfirst_core(const char *raw_path,struct ffblk *raw_output,unsigned attributes)
{
    volatile struct ffblk *output=raw_output;
    short drive;ft_u32 path=native_fs_parse_drive((ft_u32)raw_path,&drive);
    if(drive==-1){output->ff_reserved=0;native_fs_fat_errno=FS_FAT_INVALID_DRIVE;return -1;}
    int prefix=0;while(FT_B(path+prefix))++prefix;
    while(prefix>0 && FT_B(path+prefix)!='\\')--prefix;
    ft_u32 pattern=path+prefix;if(FT_B(pattern)=='\\')++pattern;
    ft_u32 name=native_runtime_malloc(sizeof(NativeFatNameWorkspace));
    if(!name){output->ff_reserved=0;native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;}
    native_runtime_memset(name,0,sizeof(NativeFatNameWorkspace));
    if(!prefix){
        ft_u32 buffer=native_runtime_malloc(FS_DIRECTORY_SECTOR_BYTES);
        if(!buffer){native_runtime_free(name);output->ff_reserved=0;native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;}
        unsigned sector=0;
        while(sector!=native_fs_root_sectors){
            native_fs_read_directory_sector(drive,native_fs_first_root_sector+sector,buffer);
            for(unsigned offset=0;offset<FS_DIRECTORY_SECTOR_BYTES;offset+=FS_ENTRY_BYTES){
                ft_u32 entry=buffer+offset;
                if(!FT_B(entry))goto root_missing;
                if(!first_allowed(entry,&attributes))continue;
                ft_lfn_cursor where={native_fs_first_root_sector+sector,offset,
                    sector?native_fs_first_root_sector+sector-1:0,0};
                int wide=first_match(drive,1,&where,entry,name,pattern);if(wide==-1)continue;
                ft_u32 iterator=new_iterator(drive,attributes,(int)(sector*FS_DIRECTORY_SECTOR_BYTES+offset)/FS_ENTRY_BYTES,0,pattern);
                output->ff_reserved=iterator;
                if(!iterator){
                    native_fs_fat_errno=FS_FAT_NO_MEMORY;native_runtime_free(buffer);native_runtime_free(name);return -1;
                }
                first_publish(output,entry,name,wide);
                native_runtime_free(buffer);native_runtime_free(name);return 0;
            }
            ++sector;
        }
root_missing:
        output->ff_reserved=0;native_runtime_free(buffer);native_runtime_free(name);native_fs_fat_errno=FS_FAT_LOOKUP_FAILED;return -1;
    }
    ft_u32 file_address=native_runtime_malloc(sizeof(ft_fat_file));
    if(!file_address){output->ff_reserved=0;native_fs_fat_errno=FS_FAT_NO_MEMORY;native_runtime_free(name);return -1;}
    native_runtime_memset(file_address,0,sizeof(ft_fat_file));
    int slot=native_fs_find_free_file_slot();
    if(slot==-1){
        native_runtime_free(file_address);native_runtime_free(name);output->ff_reserved=0;native_fs_fat_errno=FS_FAT_FILE_SLOT_UNAVAILABLE;return -1;
    }
    volatile ft_fat_file *file=(volatile ft_fat_file*)file_address;
    file->handle=slot;native_fs_file_table[slot]=file_address;
    FT_OUT(path+prefix)=0;ft_lfn_cursor directory;
    int found=native_fs_find_directory((ft_fat_file*)file,(ft_u32)raw_path,&directory,0);
    FT_OUT(path+prefix)='\\';
    if(found==-1 || !(file->entry[FS_SHORT(attributes)]&FS_ATTR_DIRECTORY)){
        native_runtime_free(file_address);native_runtime_free(name);native_fs_file_table[slot]=0;
        output->ff_reserved=0;native_fs_fat_errno=FS_FAT_DIRECTORY_OPERATION_FAILED;return -1;
    }
    unsigned bytes=native_fs_cluster_bytes;
    ft_u32 buffer=native_runtime_malloc(bytes);
    if(!buffer){
        native_runtime_free(file_address);native_runtime_free(name);native_fs_file_table[slot]=0;
        output->ff_reserved=0;native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;
    }
    unsigned cluster=file->record.first_cluster,previous=0;
    while(cluster<native_boot_ram_storage.end_marker[native_fs_fat_kind]){
        native_fs_read_directory_cluster(drive,cluster,buffer);
        for(unsigned offset=0;offset<bytes;offset+=FS_ENTRY_BYTES){
            ft_u32 entry=buffer+offset;if(!FT_B(entry))goto cluster_missing;
            if(!first_allowed(entry,&attributes))continue;
            ft_lfn_cursor where={cluster,offset,previous,0};
            int wide=first_match(drive,0,&where,entry,name,pattern);if(wide==-1)continue;
            ft_u32 iterator=new_iterator(drive,attributes,(int)offset/FS_ENTRY_BYTES,cluster,pattern);
            output->ff_reserved=iterator;
            if(!iterator){
                native_fs_fat_errno=FS_FAT_NO_MEMORY;native_runtime_free(buffer);native_runtime_free(file_address);native_runtime_free(name);
                native_fs_file_table[slot]=0;return -1;
            }
            first_publish(output,entry,name,wide);
            native_runtime_free(buffer);native_runtime_free(file_address);native_runtime_free(name);
            native_fs_file_table[slot]=0;return 0;
        }
        previous=cluster;cluster=(ft_u16)native_fs_next_cluster(drive,cluster);
    }
cluster_missing:
    native_runtime_free(buffer);native_runtime_free(file_address);native_runtime_free(name);
    native_fs_file_table[slot]=0;output->ff_reserved=0;native_fs_fat_errno=FS_FAT_LOOKUP_FAILED;return -1;
}
FT_FN(native_fs_findfirst_checked)
int native_fs_findfirst_checked(const char *path,struct ffblk *output,unsigned attributes)
{
    native_fs_fat_errno=FS_FAT_OK;
    if(native_boot_ram_storage.initialized)return native_fs_findfirst_core(path,output,attributes);
    output->ff_reserved=0;native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return -1;
}
FT_FN(native_fs_findfirst)
int native_fs_findfirst(const char *path,unsigned attributes,struct ffblk *output)
{
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return -1;}
    ft_u32 normalized=native_runtime_malloc(sizeof(NativeFatNameWorkspace));
    if(!normalized){native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;}
    native_ros_twai_sem(ROS_SEM_FILESYSTEM,ROS_SEM_WAIT_FOREVER);
    native_fs_path_split_drive((ft_u32)path,normalized);
    int result=native_fs_findfirst_checked((const char*)normalized,output,attributes);
    native_runtime_free(normalized);native_ros_sig_sem(ROS_SEM_FILESYSTEM);return result;
}
