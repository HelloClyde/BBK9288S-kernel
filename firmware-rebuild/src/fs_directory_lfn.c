/* SPDX-License-Identifier: Apache-2.0
 * Original root/subdirectory LFN creation, including partial-failure order.
 * Private recovery in progress: not part of the accepted C578 image.
 */
#include "fs_mutation_abi.h"

typedef union {ft_u32 alignment[8];ft_u8 bytes[32];} creation_entry;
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
    for(unsigned i=0;i<3;++i)entry[8+i]=extension[i];
    for(unsigned i=0;i<10;++i)entry[12+i]=0;
    FA_H((ft_u32)entry+26)=(ft_u16)cluster;
    FA_W((ft_u32)entry+28)=0;entry[11]=(ft_u8)attributes;
    ft_u16 clock[7];native_fs_read_clock_record(clock);
    unsigned time=((unsigned)clock[2]<<11)+((unsigned)clock[1]<<5)+(clock[0]>>1);
    unsigned date=((unsigned)clock[6]-1980u)*512u+(unsigned)clock[4]*32u+clock[3];
    FA_H((ft_u32)entry+22)=(ft_u16)time;
    FA_H((ft_u32)entry+24)=(ft_u16)date;
    /* Pinned C33 combine loses AND1 in this multiply/select expression.
     * Keep the parity value observable before multiplying; compare real
     * generated instructions and even/odd RTC cases in the family oracle. */
    volatile unsigned odd=clock[0]&1u;
    entry[13]=(ft_u8)(odd*100u);
    FA_H((ft_u32)entry+14)=(ft_u16)time;
    FA_H((ft_u32)entry+16)=(ft_u16)date;
    FA_H((ft_u32)entry+18)=(ft_u16)date;
}

FT_FN(native_fs_create_root_lfn)
int native_fs_create_root_lfn(int drive_word,ft_u32 path,ft_fat_file *file,
                              unsigned attributes,ft_u32 buffer,volatile ft_lfn_cursor *position)
{
    int drive=(short)drive_word;attributes=(ft_u8)attributes;
    unsigned collision=FA_H((ft_u32)file+62);
    if(collision==199){native_fs_fat_errno=collision;return -1;}
    path=root_component(path);
    ft_u8 stem[9],extension[4];
    native_fs_split_short_name(path,(ft_u32)stem,(ft_u32)extension);
    numbered_short_name(stem,path,collision);
    unsigned sector=position->current;
    if(!sector){native_fs_fat_errno=209;return -1;}
    if(file){
        FA_W((ft_u32)file+40)=sector;
        FA_H((ft_u32)file+44)=(ft_u16)(position->offset>>5);
    }
    unsigned offset=position->offset;
    native_fs_read_directory_sector(drive,position->current,buffer);
    unsigned cluster=0;
    if(attributes&16){
        cluster=(ft_u16)native_fs_allocate_cluster(drive);
        if(!cluster){native_fs_fat_errno=32;return -1;}
    }
    creation_entry entry;creation_record(&entry,stem,extension,attributes,cluster);
    native_fs_encode_directory_entry((ft_u32)&entry,buffer+offset);
    if(file)native_fs_decode_file_entry(buffer,(short)offset,file);
    if((attributes&16) && (short)native_fs_initialize_cluster(drive,cluster,0,1)==-1)return -1;
    return (short)native_fs_write_lfn_entries(drive,1,position,buffer,path);
}

FT_FN(native_fs_create_subdir_lfn)
int native_fs_create_subdir_lfn(int drive_word,ft_u32 path,ft_fat_file *file,
                                unsigned attributes,volatile ft_lfn_cursor *position)
{
    int drive=(short)drive_word;attributes=(ft_u8)attributes;
    unsigned tail=FA_H((ft_u32)file+46);
    ft_u32 buffer=native_runtime_malloc(native_fs_cluster_bytes);
    if(!buffer){native_fs_fat_errno=1;return -1;}
    unsigned collision=FA_H((ft_u32)file+62);
    if(collision==199){native_fs_fat_errno=collision;goto fail;}
    path=skip_separators(path);
    int units=(short)native_fs_name_unit_count(path);
    int required=(signed char)(units/13);
    if((short)(units%13))required=(signed char)(required+1);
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
        unsigned run=FT_B((ft_u32)file+50);
        for(;;){
            native_fs_read_directory_cluster(drive,tail,buffer);
            unsigned offset=0;
            while(offset<native_fs_cluster_bytes){
                if((int)run<required){
                    unsigned first=FT_B(buffer+offset);
                    if(first==0 || first==0xe5){
                        if(!run){position->previous=tail;position->remaining=offset;}
                        run=(ft_u8)(run+1);
                        if((int)run==required){position->current=tail;position->offset=offset;}
                    }else run=0;
                }
                if(!FT_B(buffer+offset) && (int)run==required)break;
                offset+=32;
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
        FA_H((ft_u32)file+46)=(ft_u16)position->current;
        FA_H((ft_u32)file+48)=(ft_u16)(position->offset>>5);
    }
    unsigned offset=position->offset;
    if(native_fs_read_directory_cluster(drive,(ft_u16)position->current,buffer)==-1){
        native_fs_fat_errno=197;goto fail;
    }
    unsigned cluster=0;
    if(attributes&16){
        cluster=(ft_u16)native_fs_allocate_cluster(drive);
        if(!cluster){native_fs_fat_errno=32;goto fail;}
    }
    creation_entry entry;creation_record(&entry,stem,extension,attributes,cluster);
    native_fs_encode_directory_entry((ft_u32)&entry,buffer+offset);
    if(file)native_fs_decode_file_entry(buffer,(short)offset,file);
    if(attributes&16){
        unsigned parent=FA_H((ft_u32)file+44);
        FA_H((ft_u32)file+44)=0;
        if(native_fs_initialize_cluster(drive,cluster,parent,1)==-1){native_fs_fat_errno=198;goto fail;}
    }
    int result=(short)native_fs_write_lfn_entries(drive,0,position,buffer,path);
    native_runtime_free(buffer);return result;
fail:
    native_runtime_free(buffer);return -1;
}
