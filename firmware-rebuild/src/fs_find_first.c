/* SPDX-License-Identifier: Apache-2.0 - native complete FindFirst policy. */
#include "fs_first_abi.h"
static int first_allowed(ft_u32 entry,unsigned *attributes)
{
    unsigned c=FT_B(entry);if(c==0xe5 || c=='.')return 0;
    unsigned attr=FT_B(entry+11);if((attr&15)==15)return 0;
    *attributes|=33;
    if((attr&*attributes)!=attr)return 0;
    return (int)*attributes<0 || !(*attributes&16) || (attr&16);
}
static int first_match(int drive,int root,volatile ft_lfn_cursor *where,ft_u32 entry,ft_u32 name,ft_u32 pattern)
{
    if(FT_B(entry)==5)FT_OUT(entry)=0xe5;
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
    ft_u8 decoded[32];native_fs_decode_directory_entry(entry,(ft_u32)decoded);
    output->ff_StartLump=*(const ft_u16*)(decoded+26);output->ff_attrib=decoded[11];
    output->ff_ftime=*(const ft_u16*)(decoded+22);output->ff_fdate=*(const ft_u16*)(decoded+24);
    output->ff_fsize=*(const ft_u32*)(decoded+28);output->ff_drive=0;
    native_fs_name_to_oem((const void*)name,(ft_u8*)output->ff_name,wide==1);
}
static ft_u32 new_iterator(short drive,unsigned attributes,unsigned index,unsigned cluster,ft_u32 pattern)
{
    ft_u32 allocation=native_runtime_malloc(268);if(!allocation)return 0;
    native_runtime_memset(allocation,0,268);
    volatile ft_directory_iterator *iterator=(volatile ft_directory_iterator*)allocation;
    iterator->drive=drive;iterator->attributes=attributes;iterator->index=index;
    *(volatile ft_u32*)(allocation+8)=cluster;
    native_fs_name_to_oem((const void*)pattern,(ft_u8*)iterator->pattern,0);return allocation;
}
FT_FN(native_fs_findfirst_core)
int native_fs_findfirst_core(const char *raw_path,struct ffblk *raw_output,unsigned attributes)
{
    volatile struct ffblk *output=raw_output;
    short drive;ft_u32 path=native_fs_parse_drive((ft_u32)raw_path,&drive);
    if(drive==-1){output->ff_reserved=0;native_fs_fat_errno=9;return -1;}
    int prefix=0;while(FT_B(path+prefix))++prefix;
    while(prefix>0 && FT_B(path+prefix)!='\\')--prefix;
    ft_u32 pattern=path+prefix;if(FT_B(pattern)=='\\')++pattern;
    ft_u32 name=native_runtime_malloc(522);
    if(!name){output->ff_reserved=0;native_fs_fat_errno=1;return -1;}
    native_runtime_memset(name,0,522);
    if(!prefix){
        ft_u32 buffer=native_runtime_malloc(512);
        if(!buffer){native_runtime_free(name);output->ff_reserved=0;native_fs_fat_errno=1;return -1;}
        unsigned sector=0;
        while(sector!=native_fs_root_sectors){
            native_fs_read_directory_sector(drive,native_fs_first_root_sector+sector,buffer);
            for(unsigned offset=0;offset<512;offset+=32){
                ft_u32 entry=buffer+offset;
                if(!FT_B(entry))goto root_missing;
                if(!first_allowed(entry,&attributes))continue;
                ft_lfn_cursor where={native_fs_first_root_sector+sector,offset,
                    sector?native_fs_first_root_sector+sector-1:0,0};
                int wide=first_match(drive,1,&where,entry,name,pattern);if(wide==-1)continue;
                ft_u32 iterator=new_iterator(drive,attributes,(int)(sector*512+offset)/32,0,pattern);
                output->ff_reserved=iterator;
                if(!iterator){
                    native_fs_fat_errno=1;native_runtime_free(buffer);native_runtime_free(name);return -1;
                }
                first_publish(output,entry,name,wide);
                native_runtime_free(buffer);native_runtime_free(name);return 0;
            }
            ++sector;
        }
root_missing:
        output->ff_reserved=0;native_runtime_free(buffer);native_runtime_free(name);native_fs_fat_errno=18;return -1;
    }
    ft_u32 file_address=native_runtime_malloc(80);
    if(!file_address){output->ff_reserved=0;native_fs_fat_errno=1;native_runtime_free(name);return -1;}
    native_runtime_memset(file_address,0,80);
    int slot=native_fs_find_free_file_slot();
    if(slot==-1){
        native_runtime_free(file_address);native_runtime_free(name);output->ff_reserved=0;native_fs_fat_errno=17;return -1;
    }
    volatile ft_fat_file *file=(volatile ft_fat_file*)file_address;
    file->handle=slot;native_fs_file_table[slot]=file_address;
    FT_OUT(path+prefix)=0;ft_lfn_cursor directory;
    int found=native_fs_find_directory((ft_fat_file*)file,(ft_u32)raw_path,&directory,0);
    FT_OUT(path+prefix)='\\';
    if(found==-1 || !(file->entry[11]&16)){
        native_runtime_free(file_address);native_runtime_free(name);native_fs_file_table[slot]=0;
        output->ff_reserved=0;native_fs_fat_errno=21;return -1;
    }
    unsigned bytes=native_fs_cluster_bytes;
    ft_u32 buffer=native_runtime_malloc(bytes);
    if(!buffer){
        native_runtime_free(file_address);native_runtime_free(name);native_fs_file_table[slot]=0;
        output->ff_reserved=0;native_fs_fat_errno=1;return -1;
    }
    unsigned cluster=*(const volatile ft_u16*)(file_address+30),previous=0;
    while(cluster<native_fs_end_thresholds[native_fs_fat_kind]){
        native_fs_read_directory_cluster(drive,cluster,buffer);
        for(unsigned offset=0;offset<bytes;offset+=32){
            ft_u32 entry=buffer+offset;if(!FT_B(entry))goto cluster_missing;
            if(!first_allowed(entry,&attributes))continue;
            ft_lfn_cursor where={cluster,offset,previous,0};
            int wide=first_match(drive,0,&where,entry,name,pattern);if(wide==-1)continue;
            ft_u32 iterator=new_iterator(drive,attributes,(int)offset/32,cluster,pattern);
            output->ff_reserved=iterator;
            if(!iterator){
                native_fs_fat_errno=1;native_runtime_free(buffer);native_runtime_free(file_address);native_runtime_free(name);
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
    native_fs_file_table[slot]=0;output->ff_reserved=0;native_fs_fat_errno=18;return -1;
}
FT_FN(native_fs_findfirst_checked)
int native_fs_findfirst_checked(const char *path,struct ffblk *output,unsigned attributes)
{
    native_fs_fat_errno=0;
    if(native_fs_initialized)return native_fs_findfirst_core(path,output,attributes);
    output->ff_reserved=0;native_fs_fat_errno=16;return -1;
}
FT_FN(native_fs_findfirst)
int native_fs_findfirst(const char *path,unsigned attributes,struct ffblk *output)
{
    if(!native_fs_initialized){native_fs_fat_errno=16;return -1;}
    ft_u32 normalized=native_runtime_malloc(522);
    if(!normalized){native_fs_fat_errno=1;return -1;}
    native_ros_twai_sem(1,-1);
    native_fs_path_split_drive((ft_u32)path,normalized);
    int result=native_fs_findfirst_checked((const char*)normalized,output,attributes);
    native_runtime_free(normalized);native_ros_sig_sem(1);return result;
}
