/* SPDX-License-Identifier: Apache-2.0
 * Directory search and create-mode free-group/short-alias planning. */
#include "native_fs_fat_errors.h"
#include "native_fs_fat_names.h"
#include "fs_first_abi.h"
static int sep(unsigned c){return c=='/' || c=='\\';}
static void clear_location(volatile ft_lfn_cursor *p)
{p->current=0;p->offset=0;p->previous=0;p->remaining=0;}
static void clear_bitmap(volatile ft_u8 *bitmap)
{for(unsigned i=0;i<32;++i)bitmap[i]=0;}
static void remember_alias(ft_u32 entry,const ft_u8 *base,const ft_u8 *extension,volatile ft_u8 *bitmap)
{
    int equal=1;
    for(unsigned i=0;i<3;++i)if(extension[i]!=FT_B(entry+FS_SHORT(extension)+i))equal=0;
    if(!equal)return;
    unsigned position=0;
    while(position<=7){
        if(FT_B(entry+position)=='~' && ((FT_B(entry+position+1)-'0')&255)<=9)break;
        if(base[position]!=FT_B(entry+position)){equal=0;break;}
        ++position;
    }
    if(!equal || position>6)return;
    unsigned number=0;
    while(++position<=7)number=(ft_u16)(number*10+FT_B(entry+position)-'0');
    number=(ft_u16)(number-1);
    /* Valid original aliases number1..256. Corrupt suffixes write outside
     * the native32-byte stack bitmap and are outside the defined domain. */
    bitmap[number>>3]|=(ft_u8)(1u<<(number&7));
}
static void select_alias(volatile ft_fat_file *file,const volatile ft_u8 *bitmap)
{
    if(file->flags)return;
    unsigned chosen=0,byte=0;int found=0;
    for(;byte<32;++byte){
        unsigned bits=bitmap[byte];if(bits==255)continue;
        unsigned bit=0;while(bit<8 && ((bits>>bit)&1))++bit;
        if(bit<8){chosen=(ft_u16)(byte*8+bit);found=1;break;}
    }
    if(!chosen && byte!=0)file->flags=0xc7;
    else file->flags=(ft_u16)(chosen+1);
    (void)found;
}
static void note_free(volatile ft_fat_file *file,volatile ft_lfn_cursor *where,
                      unsigned location,unsigned offset,int needed,unsigned *run,int *found)
{
    if(!*run){where->previous=location;where->remaining=offset;}
    *run=(ft_u8)(*run+1);file->last_cluster=(ft_u16)*run;
    if((int)*run==needed){where->current=location;where->offset=offset;*found=1;}
}
FT_FN(native_fs_find_directory)
int native_fs_find_directory(ft_fat_file *raw,ft_u32 original_path,volatile ft_lfn_cursor *where,int mode)
{
    volatile ft_fat_file *file=raw;
    ft_u32 sector_buffer=native_runtime_malloc(FS_DIRECTORY_SECTOR_BYTES);
    if(!sector_buffer){native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;}
    short drive;ft_u32 path=native_fs_parse_drive(original_path,&drive);
    if(drive==-1){native_runtime_free(sector_buffer);native_fs_fat_errno=FS_FAT_INVALID_DRIVE;return -1;}
    ft_u32 cluster_buffer=native_runtime_malloc(native_fs_cluster_bytes);
    if(!cluster_buffer){native_runtime_free(sector_buffer);native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;}
    unsigned run=0;int free_found=0,root_free_eligible=0,needs_lfn=0,needed=1;
    volatile ft_u8 bitmap[32];ft_u8 base[9],extension[4];
    if(mode==1){
        while(sep(FT_B(path)))++path;
        unsigned length=0;while(FT_B(path+length))++length;
        unsigned last=length;
        while(last>0 && !sep(FT_B(path+last)))--last;
        root_free_eligible=!sep(FT_B(path+last));
        if(!root_free_eligible)++last;
        needs_lfn=(signed char)native_fs_name_needs_lfn(original_path);
        if(needs_lfn==1){
            clear_bitmap(bitmap);
            int units=(short)native_fs_name_unit_count(path+last);
            needed=(signed char)(units/FS_LFN_UNITS);
            if((short)(units%FS_LFN_UNITS))needed=(signed char)(needed+1);
            needed=(signed char)(needed+1);
            run=0;
            native_fs_split_short_name(path+last,(ft_u32)base,(ft_u32)extension);
        }
    }
    clear_location(where);file->drive=drive;
    unsigned root_start=native_fs_first_root_sector,root_index=0,cluster=0,previous=0,offset=0;
    ft_u32 entry=0,remaining=0;ft_lfn_cursor candidate;
    while(root_index<native_fs_root_sectors){
        native_fs_read_directory_sector(drive,root_start+root_index,sector_buffer);
        for(offset=0;offset<=FS_DIRECTORY_SECTOR_BYTES-1;offset=(ft_u16)(offset+FS_ENTRY_BYTES)){
            entry=sector_buffer+offset;
            if(mode==1 && root_free_eligible && !free_found && (int)run<needed){
                unsigned first=FT_B(entry);
                if(!first || first==FS_FAT_DELETED)note_free(file,where,root_start+root_index,offset,needed,&run,&free_found);
                else{run=0;where->previous=0;where->remaining=0;}
            }
            if(mode==1 && needs_lfn==1 && FT_B(entry) && FT_B(entry)!=FS_FAT_DELETED && (FT_B(entry+FS_SHORT(attributes))&FS_LFN_ATTRIBUTES)!=FS_LFN_ATTRIBUTES)
                remember_alias(entry,base,extension,bitmap);
            if(!FT_B(entry)){
                native_fs_fat_errno=FS_FAT_LOOKUP_FAILED;
                if(mode!=1)goto missing_both;
                if(needs_lfn==1){select_alias(file,bitmap);if((int)run==needed)goto missing_both;}
                else{
                    file->root_sector=where->previous;file->nth_entry=(ft_u16)where->remaining>>FS_ENTRY_SHIFT;
                    goto missing_both;
                }
            }else if(FT_B(entry)==FS_FAT_DELETED || FT_B(entry)=='.')continue;
            if((FT_B(entry+FS_SHORT(attributes))&FS_LFN_ATTRIBUTES)==FS_LFN_ATTRIBUTES)continue;
            candidate=(ft_lfn_cursor){root_start+root_index,offset,root_index?root_start+root_index-1:0,0};
            if(FT_B(entry)==FS_SHORT_E5_ESCAPE)FT_OUT(entry)=FS_FAT_DELETED;
            remaining=native_fs_match_component(drive,1,&candidate,entry,path);
            if(!remaining)continue;
            file->root_sector=root_start+root_index;file->nth_entry=offset>>FS_ENTRY_SHIFT;file->position=(int)((ft_u32)file->position+1u);
            run=0;free_found=0;clear_location(where);clear_bitmap(bitmap);path=remaining;
            goto matched;
        }
        root_index=(ft_u16)(root_index+1);
    }
    /* Native full-root exhaustion frees only the sector buffer. */
    native_runtime_free(sector_buffer);native_fs_fat_errno=FS_FAT_LOOKUP_FAILED;return -1;
matched:
    {
        unsigned attr=FT_B(entry+FS_SHORT(attributes)),high=FT_B(entry+FS_SHORT(first_cluster[1])),low=FT_B(entry+FS_SHORT(first_cluster));
        cluster=low|(high<<8);
        if(!(attr&FS_ATTR_DIRECTORY) || !native_runtime_strlen(remaining)){
            native_fs_decode_directory_entry(entry,(ft_u32)file->entry);
            native_runtime_free(cluster_buffer);native_runtime_free(sector_buffer);
            where->current=candidate.current;where->offset=candidate.offset;
            where->previous=candidate.previous;where->remaining=candidate.remaining;return 0;
        }
    }
    /* Native previous-chain local is not reset at a nested-directory match. */
    file->nth_entry=cluster;
next_cluster:
    native_fs_read_directory_cluster(drive,cluster,cluster_buffer);
    file->subdirectory_cluster=cluster;
    for(offset=0;offset<native_fs_cluster_bytes;offset=(ft_u16)(offset+FS_ENTRY_BYTES)){
        entry=cluster_buffer+offset;
        if(mode==1 && !free_found && (int)run<needed){
            unsigned first=FT_B(entry);
            if(!first || first==FS_FAT_DELETED)note_free(file,where,cluster,offset,needed,&run,&free_found);
            else{run=0;where->previous=0;where->remaining=0;}
        }
        if(mode==1 && needs_lfn==1 && FT_B(entry) && FT_B(entry)!=FS_FAT_DELETED && (FT_B(entry+FS_SHORT(attributes))&FS_LFN_ATTRIBUTES)!=FS_LFN_ATTRIBUTES)
            remember_alias(entry,base,extension,bitmap);
        if(!FT_B(entry)){
            native_fs_fat_errno=FS_FAT_LOOKUP_FAILED;
            if(mode!=1)goto missing_both;
            if(needs_lfn==1){select_alias(file,bitmap);if((int)run==needed)goto missing_both;}
            else{
                file->subdirectory_cluster=(ft_u16)where->previous;file->nth_in_cluster=(ft_u16)where->remaining>>FS_ENTRY_SHIFT;
                goto missing_both;
            }
        }else if(FT_B(entry)==FS_FAT_DELETED || FT_B(entry)=='.')continue;
        if((FT_B(entry+FS_SHORT(attributes))&FS_LFN_ATTRIBUTES)==FS_LFN_ATTRIBUTES)continue;
        candidate=(ft_lfn_cursor){cluster,offset,previous,0};
        if(FT_B(entry)==FS_SHORT_E5_ESCAPE)FT_OUT(entry)=FS_FAT_DELETED;
        remaining=native_fs_match_component(drive,0,&candidate,entry,path);
        if(!remaining)continue;
        file->position=(int)((ft_u32)file->position+1u);run=0;free_found=0;file->nth_in_cluster=offset>>FS_ENTRY_SHIFT;
        clear_location(where);clear_bitmap(bitmap);path=remaining;goto matched;
    }
    {
        unsigned next=(ft_u16)native_fs_next_cluster(drive,cluster);
        if(next<native_fs_end_cluster){
            previous=cluster;
            /* Two real queries are visible in the native cache frequency. */
            cluster=(ft_u16)native_fs_next_cluster(drive,cluster);goto next_cluster;
        }
    }
    select_alias(file,bitmap);
    native_runtime_free(cluster_buffer);native_runtime_free(sector_buffer);
    native_fs_fat_errno=FS_FAT_LOOKUP_FAILED;return -1;
missing_both:
    native_runtime_free(sector_buffer);native_runtime_free(cluster_buffer);return -1;
}
