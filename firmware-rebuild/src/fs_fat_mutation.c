/* SPDX-License-Identifier: Apache-2.0
 * Native FAT12/16 update and circular allocation/free-chain policy.
 * FAT12 marks dirty before modifying a byte; FAT16 modifies the word first.
 * That ordering is retained for mapped buffer/metadata aliases.
 */
#include "fs_mutation_abi.h"
static volatile ft_sector_record *
write_record(int drive,unsigned sector,int mark_before,int *fresh)
{
    for(unsigned i=0;i<8;++i){
        volatile ft_sector_record *p=&native_fs_fat_cache[i];
        if(p->sector==sector){
            if(mark_before){p->dirty=1;p->hits+=1;}
            *fresh=0;return p;
        }
    }
    unsigned minimum=~0u,victim=0;
    for(unsigned i=0;i<8;++i){
        unsigned hits=native_fs_fat_cache[i].hits;
        if(hits<=minimum){minimum=hits;victim=i;}
    }
    volatile ft_sector_record *p=&native_fs_fat_cache[victim];
    if(p->dirty==1){
        if(native_fs_block_write(0,p->sector,1,p->buffer)==-1){native_fs_fat_errno=198;return 0;}
        if(native_fs_first_fat!=native_fs_second_fat && native_fs_block_write(0,p->sector+native_fs_sectors_per_fat,1,p->buffer)==-1){native_fs_fat_errno=198;return 0;}
    }
    if(native_fs_block_read(0,sector,1,p->buffer)==-1){native_fs_fat_errno=197;return 0;}
    if(mark_before){p->drive=(short)drive;p->sector=sector;p->dirty=1;p->hits=1;}
    *fresh=1;return p;
}

FT_FN(native_fs_set_next_cluster)
int native_fs_set_next_cluster(int drive,unsigned raw_cluster,unsigned raw_value)
{
    unsigned cluster=(ft_u16)raw_cluster,value=(ft_u16)raw_value;
    if(cluster>=(unsigned)native_fs_cluster_count+2u || cluster<=1u)return -1;
    int fresh;
    if(native_fs_fat_kind==1){
        unsigned position=cluster*3u/2u,sector=native_fs_first_fat+(position>>9),offset=position&511u;
        unsigned low=(cluster&1u)?(value&15u)<<4:value&255u;
        unsigned high=(cluster&1u)?(value>>4)&255u:(value&0xf00u)>>8;
        volatile ft_sector_record *p=write_record((short)drive,sector,1,&fresh);
        if(!p)return -1;
        ft_u32 buffer=p->buffer;
        if(cluster&1u)FT_OUT(buffer+offset)=(ft_u8)(low|(FT_B(buffer+offset)&15u));
        else FT_OUT(buffer+offset)=(ft_u8)low;
        if(++offset==512){
            p=write_record((short)drive,sector+1,1,&fresh);
            if(!p)return -1;
            buffer=p->buffer;offset=0;
        }
        if(cluster&1u)FT_OUT(buffer+offset)=(ft_u8)high;
        else FT_OUT(buffer+offset)=(ft_u8)(high|(FT_B(buffer+offset)&0xf0u));
        return 0;
    }
    unsigned sector=native_fs_first_fat+(cluster>>8);
    volatile ft_sector_record *p=write_record((short)drive,sector,0,&fresh);
    if(!p)return -1;
    FA_H(p->buffer+2u*(cluster&255u))=(ft_u16)value;
    if(fresh){p->drive=(short)drive;p->sector=sector;p->dirty=1;p->hits=1;}
    else{p->dirty=1;p->hits+=1;}
    return 0;
}

FT_FN(native_fs_allocate_cluster)
unsigned native_fs_allocate_cluster(int drive)
{
    unsigned limit=(ft_u16)(native_fs_cluster_count+2u);
    for(unsigned attempts=0;attempts<native_fs_cluster_count;++attempts){
        if((ft_u16)native_fs_next_cluster((short)drive,native_fs_next_free_hint)==0){
            native_fs_set_next_cluster((short)drive,native_fs_next_free_hint,native_fs_end_cluster);
            unsigned found=native_fs_next_free_hint;
            native_fs_next_free_hint=(ft_u16)(native_fs_next_free_hint+1u);
            if(native_fs_next_free_hint>=limit)native_fs_next_free_hint=2;
            return found;
        }
        native_fs_next_free_hint=(ft_u16)(native_fs_next_free_hint+1u);
        if(native_fs_next_free_hint>=limit)native_fs_next_free_hint=2;
    }
    return 0;
}

FT_FN(native_fs_release_cluster_chain)
int native_fs_release_cluster_chain(int drive,unsigned raw_cluster)
{
    unsigned cluster=(ft_u16)raw_cluster;
    unsigned end=native_fs_end_cluster;
    if(cluster>=end)return (int)end;
    unsigned limit=(unsigned)native_fs_cluster_count+2u;
    if(cluster>=limit || cluster<=1u)return (int)limit;
    do{
        unsigned next=(ft_u16)native_fs_next_cluster((short)drive,cluster);
        if(native_fs_set_next_cluster((short)drive,cluster,0)==-1)return -1;
        native_fs_cluster_to_sector((short)drive,cluster);
        cluster=next;
        end=native_fs_end_cluster;
    }while(cluster<end);
    return (int)end;
}
