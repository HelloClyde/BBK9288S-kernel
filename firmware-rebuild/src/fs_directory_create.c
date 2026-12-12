/* SPDX-License-Identifier: Apache-2.0
 * FAT short entries, directory allocation, and path creation dispatch.
 */
#include "fs_mutation_abi.h"

static void stamp_entry(ft_u8 *entry,ft_u16 *clock)
{
    unsigned time=(clock[2]<<11)+(clock[1]<<5)+(clock[0]>>1);
    unsigned date=((clock[6]-1980u)<<9)+(clock[4]<<5)+clock[3];
    FA_H((ft_u32)entry+22)=(ft_u16)time;
    FA_H((ft_u32)entry+24)=(ft_u16)date;
    volatile unsigned odd=clock[0]&1u;
    entry[13]=(ft_u8)(odd*100u);
    FA_H((ft_u32)entry+14)=(ft_u16)time;
    FA_H((ft_u32)entry+16)=(ft_u16)date;
    FA_H((ft_u32)entry+18)=(ft_u16)date;
}

FT_FN(native_fs_component_separator)
ft_u32 native_fs_component_separator(ft_u32 path)
{
    unsigned left=native_runtime_strlen(path);
    while(FT_B(path)=='\\' || FT_B(path)=='/'){
        --left;++path;if(!left)return 0;
    }
    --left;
    while(left){
        ++path;
        if(FT_B(path)=='\\' || FT_B(path)=='/')return path;
        --left;
    }
    return 0;
}

FT_FN(native_fs_pack_short_entry_name)
void native_fs_pack_short_entry_name(ft_u32 base,unsigned raw_offset,ft_u32 path)
{
    ft_u32 out=base+(ft_u16)raw_offset;
    if(FT_B(path)=='\\')++path;
    short source=0,dest=0;
    while(dest<=7 && FT_B(path+source) && FT_B(path+source)!='.'){
        if(FT_B(path+source)!=' ')FT_OUT(out+dest++)=FT_B(path+source);
        ++source;
    }
    while(dest<=7)FT_OUT(out+dest++)=' ';
    while(FT_B(path+source) && FT_B(path+source)!='.')++source;
    if(FT_B(path+source)=='.')++source;
    while(dest<=10 && FT_B(path+source) && FT_B(path+source)!='.'){
        if(FT_B(path+source)!=' ')FT_OUT(out+dest++)=FT_B(path+source);
        ++source;
    }
    while(dest<=10)FT_OUT(out+dest++)=' ';
}

FT_FN(native_fs_decode_file_entry)
unsigned native_fs_decode_file_entry(ft_u32 base,int offset,ft_fat_file *file)
{return native_fs_decode_directory_entry(base+(short)offset,(ft_u32)file+4u);}

FT_FN(native_fs_can_pack_short_name)
unsigned native_fs_can_pack_short_name(ft_u32 path)
{
    unsigned i=0,n=0;
    while(FT_B(path+i) && FT_B(path+i)!='.')++i;
    if(i>8)return 0;
    if(!FT_B(path+i))return 1;
    ++i;
    while(FT_B(path+i) && FT_B(path+i)!='.'){++i;++n;}
    return FT_B(path+i)!='.' && n<=3;
}

FT_FN(native_fs_initialize_cluster)
int native_fs_initialize_cluster(int drive,unsigned cluster,unsigned parent,int mode)
{
    ft_u32 buffer=native_runtime_malloc(native_fs_cluster_bytes);
    if(!buffer){native_fs_fat_errno=1;return -1;}
    unsigned bytes=native_fs_cluster_bytes;
    for(unsigned i=0;i<bytes;++i)FT_OUT(buffer+i)=0;
    ft_u16 clock[7];native_fs_read_clock_record(clock);
    if((signed char)mode==1){
        ft_u8 entry[32] __attribute__((aligned(4)));
        entry[0]='.';for(unsigned i=1;i<11;++i)entry[i]=' ';
        entry[11]=16;for(unsigned i=12;i<22;++i)entry[i]=0;
        unsigned time=(clock[2]<<11)+(clock[1]<<5)+(clock[0]>>1);
        unsigned date=((clock[6]-1980u)<<9)+(clock[4]<<5)+clock[3];
        FA_H((ft_u32)entry+22)=(ft_u16)time;FA_H((ft_u32)entry+24)=(ft_u16)date;
        FA_H((ft_u32)entry+26)=(ft_u16)cluster;FA_W((ft_u32)entry+28)=0;
        native_fs_encode_directory_entry((ft_u32)entry,buffer);
        entry[1]='.';FA_H((ft_u32)entry+26)=(ft_u16)parent;
        native_fs_encode_directory_entry((ft_u32)entry,buffer+32u);
    }
    native_fs_write_directory_cluster((short)drive,(ft_u16)cluster,buffer);
    native_runtime_free(buffer);return 0;
}

FT_FN(native_fs_create_root_short)
int native_fs_create_root_short(int drive,ft_u32 name,ft_fat_file *file,unsigned attr,ft_u32 buffer)
{
    drive=(short)drive;attr=(ft_u8)attr;
    native_fs_uppercase_oem(name);
    if(!file->root_sector){native_fs_fat_errno=209;return -1;}
    native_fs_read_directory_sector(drive,file->root_sector,buffer);
    ft_u8 entry[32] __attribute__((aligned(4)));native_fs_pack_short_entry_name((ft_u32)entry,0,name);
    unsigned cluster=0;
    if(attr&16u){
        cluster=(ft_u16)native_fs_allocate_cluster(drive);
        if(!cluster){native_fs_fat_errno=32;return -1;}
    }
    for(unsigned i=12;i<22;++i)entry[i]=0;
    FA_H((ft_u32)entry+26)=(ft_u16)cluster;FA_W((ft_u32)entry+28)=0;entry[11]=(ft_u8)attr;
    ft_u16 clock[7];native_fs_read_clock_record(clock);stamp_entry(entry,clock);
    native_fs_encode_directory_entry((ft_u32)entry,buffer+file->nth_entry*32u);
    if(!(attr&16u))native_fs_decode_file_entry(buffer,(short)(file->nth_entry*32u),file);
    if((short)native_fs_write_directory_sector(drive,file->root_sector,buffer)==-1)return -1;
    if((attr&16u) && (short)native_fs_initialize_cluster(drive,cluster,0,1)==-1)return -1;
    return 0;
}

FT_FN(native_fs_create_subdir_short)
int native_fs_create_subdir_short(int drive,ft_u32 name,ft_fat_file *file,unsigned attr)
{
    drive=(short)drive;attr=(ft_u8)attr;
    unsigned cluster=file->subdirectory_cluster;
    ft_u32 buffer=native_runtime_malloc(native_fs_cluster_bytes);
    if(!buffer){native_fs_fat_errno=1;return -1;}
    native_fs_uppercase_oem(name);
    if(!file->last_cluster){
        unsigned next;
        while((next=(ft_u16)native_fs_next_cluster(drive,cluster))<native_fs_end_cluster)cluster=next;
        unsigned fresh=(ft_u16)native_fs_allocate_cluster(drive);
        if(!fresh){native_runtime_free(buffer);return -1;}
        native_fs_set_next_cluster(drive,cluster,fresh);
        native_fs_initialize_cluster(drive,fresh,0,0);
        cluster=fresh;
        if(file){file->subdirectory_cluster=(ft_u16)cluster;file->nth_in_cluster=0;}
    }
    native_fs_read_directory_cluster(drive,cluster,buffer);
    ft_u8 entry[32] __attribute__((aligned(4)));native_fs_pack_short_entry_name((ft_u32)entry,0,name);
    unsigned child=0;
    if(attr&16u){
        child=(ft_u16)native_fs_allocate_cluster(drive);
        /* Native failure exit retains this allocated directory buffer. */
        if(!child){native_fs_fat_errno=32;return -1;}
    }
    for(unsigned i=12;i<22;++i)entry[i]=0;
    FA_H((ft_u32)entry+26)=(ft_u16)child;FA_W((ft_u32)entry+28)=0;entry[11]=(ft_u8)attr;
    ft_u16 clock[7];native_fs_read_clock_record(clock);stamp_entry(entry,clock);
    native_fs_encode_directory_entry((ft_u32)entry,buffer+file->nth_in_cluster*32u);
    if(file)native_fs_decode_file_entry(buffer,(short)(file->nth_in_cluster*32u),file);
    int status=(short)native_fs_write_directory_cluster(drive,cluster,buffer);
    if(status!=-1 && (attr&16u)){
        unsigned parent=file->nth_entry;file->nth_entry=0;
        status=(short)native_fs_initialize_cluster(drive,child,parent,1);
    }
    native_runtime_free(buffer);return status==-1?-1:0;
}

FT_FN(native_fs_create_entry)
int native_fs_create_entry(ft_fat_file *file,ft_u32 path,volatile ft_lfn_cursor *cursor,unsigned attr)
{
    attr=(ft_u8)attr;
    ft_u32 buffer=native_runtime_malloc(512);
    if(!buffer){native_fs_fat_errno=1;return -1;}
    ft_u16 length=0;
    while(FT_B(path+length))++length;
    while(FT_B(path+length-1u)=='.'){FT_OUT(path+length-1u)=0;--length;}
    short drive;
    ft_u32 component=native_fs_parse_drive(path,&drive);
    if(drive==-1){native_fs_fat_errno=9;return -1;}
    file->drive=drive;
    int result=-1;
    if(file->subdirectory_cluster){
        file->root_sector=0;
        while(FT_B(component)=='\\' || FT_B(component)=='/')++component;
        ft_u16 skipped=0;
        while((int)skipped<file->position){
            while(FT_B(component) && FT_B(component)!='\\' && FT_B(component)!='/')++component;
            if(!FT_B(component))goto done;
            ++skipped;++component;
        }
        if(!FT_B(component) || native_fs_component_separator(component))goto done;
        if((short)native_fs_name_needs_lfn(component)==1)
            result=native_fs_create_subdir_lfn(drive,component,file,attr,cursor);
        else result=native_fs_create_subdir_short(drive,component,file,attr);
    }else{
        file->position=0;
        if(native_fs_component_separator(component))goto done;
        if((short)native_fs_name_needs_lfn(component)==1)
            result=native_fs_create_root_lfn(drive,component,file,attr,buffer,cursor);
        else result=native_fs_create_root_short(drive,component,file,attr,buffer);
    }
done:
    native_runtime_free(buffer);return result==-1?-1:0;
}
