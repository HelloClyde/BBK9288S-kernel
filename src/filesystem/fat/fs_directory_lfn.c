/* SPDX-License-Identifier: Apache-2.0
 * Original root/subdirectory LFN creation, including partial-failure order.
 * Private recovery in progress: not part of the accepted C578 image.
 */
#include "native_fs_fat_errors.h"
#include "native_fs_fat_names.h"
#include "fs_mutation_abi.h"

typedef union {ft_u32 alignment[8];ft_u8 bytes[FS_ENTRY_BYTES];} creation_entry;
_Static_assert(sizeof(creation_entry)==32,"FAT directory creation record");

static ft_u32 skip_separators(ft_u32 path)
{
    while(FT_B(path)=='\\' || FT_B(path)=='/')++path;
    return path;
}

static ft_u32 root_component(ft_u32 path)
{
    path=skip_separators(path);
    ft_u16 after=0,index=0;
    while(index<native_runtime_strlen(path)){
        unsigned c=FT_B(path+index);
        if(c=='\\' || c=='/')after=(ft_u16)(index+1);
        index=(ft_u16)(index+1);
    }
    return path+after;
}

static void numbered_short_name(ft_u8 *stem,ft_u32 path,unsigned collision)
{
    if(native_fs_can_pack_short_name(path))return;
    int digits=collision<=9 ? 1 : collision<=99 ? 2 : 3;
    unsigned used=0;
    while((int)used<7-digits && stem[used]!=' ')used=(ft_u8)(used+1);
    unsigned boundary=0;
    while(boundary<(ft_u16)used)
        boundary=(ft_u16)(boundary+(stem[boundary]>128 ? 2 : 1));
    if(boundary>(ft_u16)used)used=(ft_u8)(used-1);
    stem[used]='~';
    for(int left=digits;left>0;--left){
        stem[used+(unsigned)left]=(ft_u8)('0'+collision%10);
        collision=(ft_u16)(collision/10);
    }
    unsigned end=(ft_u8)((signed char)used+digits+1);
    while(end<=7)stem[end++]=' ';
}

static void creation_record(creation_entry *record,const ft_u8 *stem,const ft_u8 *extension,
                            unsigned attributes,unsigned cluster)
{
    ft_u8 *entry=record->bytes;
    for(unsigned i=0;i<8;++i)entry[i]=stem[i];
    for(unsigned i=0;i<3;++i)entry[FS_SHORT(extension)+i]=extension[i];
    for(unsigned i=0;i<10;++i)entry[FS_SHORT(reserved)+i]=0;
    FA_H((ft_u32)entry+FS_SHORT(first_cluster))=(ft_u16)cluster;
    FA_W((ft_u32)entry+FS_SHORT(file_size))=0;entry[FS_SHORT(attributes)]=(ft_u8)attributes;
    fs_calendar_clock clock;native_fs_read_clock_record(&clock);
    unsigned time=fs_calendar_time(&clock);
    unsigned date=fs_calendar_date(&clock);
    FA_H((ft_u32)entry+FS_SHORT(write_time))=(ft_u16)time;
    FA_H((ft_u32)entry+FS_SHORT(write_date))=(ft_u16)date;
    /* Pinned C33 combine loses AND1 in this multiply/select expression.
     * Keep the parity value observable before multiplying; compare real
     * generated instructions and even/odd RTC cases in the family oracle. */
    volatile unsigned odd=clock.second&1u;
    entry[FS_SHORT(create_fraction)]=(ft_u8)(odd*100u);
    FA_H((ft_u32)entry+FS_SHORT(create_time))=(ft_u16)time;
    FA_H((ft_u32)entry+FS_SHORT(create_date))=(ft_u16)date;
    FA_H((ft_u32)entry+FS_SHORT(access_date))=(ft_u16)date;
}

FT_FN(native_fs_create_root_lfn)
int native_fs_create_root_lfn(int drive_word,ft_u32 path,ft_fat_file *file,
                              unsigned attributes,ft_u32 buffer,volatile ft_lfn_cursor *position)
{
    int drive=(short)drive_word;attributes=(ft_u8)attributes;
    unsigned collision=FS_FILE_VIEW(file).flags;
    if(collision==FS_FAT_SHORT_NAME_LIMIT){native_fs_fat_errno=collision;return -1;}
    path=root_component(path);
    ft_u8 stem[9],extension[4];
    native_fs_split_short_name(path,(ft_u32)stem,(ft_u32)extension);
    numbered_short_name(stem,path,collision);
    unsigned sector=position->current;
    if(!sector){native_fs_fat_errno=FS_FAT_NO_DIRECTORY_SECTOR;return -1;}
    if(file){
        FS_FILE_VIEW(file).root_sector=sector;
        FS_FILE_VIEW(file).nth_entry=(ft_u16)(position->offset>>FS_ENTRY_SHIFT);
    }
    unsigned offset=position->offset;
    native_fs_read_directory_sector(drive,position->current,buffer);
    unsigned cluster=0;
    if(attributes&FS_ATTR_DIRECTORY){
        cluster=(ft_u16)native_fs_allocate_cluster(drive);
        if(!cluster){native_fs_fat_errno=FS_FAT_NO_FREE_CLUSTER;return -1;}
    }
    creation_entry entry;creation_record(&entry,stem,extension,attributes,cluster);
    native_fs_encode_directory_entry((ft_u32)&entry,buffer+offset);
    if(file)native_fs_decode_file_entry(buffer,(short)offset,file);
    if((attributes&FS_ATTR_DIRECTORY) && (short)native_fs_initialize_cluster(drive,cluster,0,1)==-1)return -1;
    return (short)native_fs_write_lfn_entries(drive,1,position,buffer,path);
}

FT_FN(native_fs_create_subdir_lfn)
int native_fs_create_subdir_lfn(int drive_word,ft_u32 path,ft_fat_file *file,
                                unsigned attributes,volatile ft_lfn_cursor *position)
{
    int drive=(short)drive_word;attributes=(ft_u8)attributes;
    unsigned tail=FS_FILE_VIEW(file).subdirectory_cluster;
    ft_u32 buffer=native_runtime_malloc(native_fs_cluster_bytes);
    if(!buffer){native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;}
    unsigned collision=FS_FILE_VIEW(file).flags;
    if(collision==FS_FAT_SHORT_NAME_LIMIT){native_fs_fat_errno=collision;goto fail;}
    path=skip_separators(path);
    int units=(short)native_fs_name_unit_count(path);
    int required=(signed char)(units/FS_LFN_UNITS);
    if((short)(units%FS_LFN_UNITS))required=(signed char)(required+1);
    required=(signed char)(required+1);
    ft_u8 stem[9],extension[4];
    native_fs_split_short_name(path,(ft_u32)stem,(ft_u32)extension);
    if(!position->current){
        for(;;){
            unsigned next=(ft_u16)native_fs_next_cluster(drive,tail);
            if(next>=native_fs_end_cluster)break;
            tail=next;
        }
        unsigned next=(ft_u16)native_fs_allocate_cluster(drive);
        if(!next)goto fail;
        native_fs_set_next_cluster(drive,tail,next);
        native_fs_initialize_cluster(drive,next,0,0);tail=next;
        unsigned run=FS_FILE_VIEW(file).lfn_run;
        for(;;){
            native_fs_read_directory_cluster(drive,tail,buffer);
            unsigned offset=0;
            while(offset<native_fs_cluster_bytes){
                if((int)run<required){
                    unsigned first=FT_B(buffer+offset);
                    if(first==0 || first==FS_FAT_DELETED){
                        if(!run){position->previous=tail;position->remaining=offset;}
                        run=(ft_u8)(run+1);
                        if((int)run==required){position->current=tail;position->offset=offset;}
                    }else run=0;
                }
                if(!FT_B(buffer+offset) && (int)run==required)break;
                offset+=FS_ENTRY_BYTES;
            }
            if(offset<native_fs_cluster_bytes && !FT_B(buffer+offset) && (int)run==required)break;
            next=(ft_u16)native_fs_next_cluster(drive,tail);
            /* The factory back edge keeps tail unchanged here. Normally the
             * newly allocated cluster is EOC. A changed/failed FAT write can
             * therefore keep rereading it; do not silently repair that path. */
            if(next<native_fs_end_cluster)continue;
            if((int)run>=required)break;
            next=(ft_u16)native_fs_allocate_cluster(drive);
            if(!next)goto fail;
            native_fs_set_next_cluster(drive,tail,next);
            native_fs_initialize_cluster(drive,next,0,0);
            /* Unlike the first extension, 0207C07C jumps back without
             * assigning the allocated cluster to tail. Continue scanning
             * the previous buffer with the carried run, as the factory does. */
        }
    }
    numbered_short_name(stem,path,collision);
    if(file){
        FS_FILE_VIEW(file).subdirectory_cluster=(ft_u16)position->current;
        FS_FILE_VIEW(file).nth_in_cluster=(ft_u16)(position->offset>>FS_ENTRY_SHIFT);
    }
    unsigned offset=position->offset;
    if(native_fs_read_directory_cluster(drive,(ft_u16)position->current,buffer)==-1){
        native_fs_fat_errno=FS_FAT_READ_FAILED;goto fail;
    }
    unsigned cluster=0;
    if(attributes&FS_ATTR_DIRECTORY){
        cluster=(ft_u16)native_fs_allocate_cluster(drive);
        if(!cluster){native_fs_fat_errno=FS_FAT_NO_FREE_CLUSTER;goto fail;}
    }
    creation_entry entry;creation_record(&entry,stem,extension,attributes,cluster);
    native_fs_encode_directory_entry((ft_u32)&entry,buffer+offset);
    if(file)native_fs_decode_file_entry(buffer,(short)offset,file);
    if(attributes&FS_ATTR_DIRECTORY){
        unsigned parent=FS_FILE_VIEW(file).nth_entry;
        FS_FILE_VIEW(file).nth_entry=0;
        if(native_fs_initialize_cluster(drive,cluster,parent,1)==-1){native_fs_fat_errno=FS_FAT_WRITE_FAILED;goto fail;}
    }
    int result=(short)native_fs_write_lfn_entries(drive,0,position,buffer,path);
    native_runtime_free(buffer);return result;
fail:
    native_runtime_free(buffer);return -1;
}
