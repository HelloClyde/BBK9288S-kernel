/* SPDX-License-Identifier: Apache-2.0 - complete native FAT12/16 next lookup. */
#include "fs_traversal_abi.h"
#include "native_fs_fat_cache.h"
/* The original uses sector-only keys, no empty-slot shortcut, and the last
 * minimum-frequency record on ties. Dirty writeback precedes every new read. */
static int fat_buffer(int drive,unsigned sector,ft_u32 *buffer)
{
    for(unsigned i=0;i<FS_FAT_CACHE_COUNT;++i)if(native_fs_fat_cache[i].sector==sector){
        native_fs_fat_cache[i].hits+=1;*buffer=native_fs_fat_cache[i].buffer;return 0;
    }
    unsigned chosen=0,least=~0u;
    for(unsigned i=0;i<FS_FAT_CACHE_COUNT;++i)if(native_fs_fat_cache[i].hits<=least){least=native_fs_fat_cache[i].hits;chosen=i;}
    volatile ft_sector_record *record=&native_fs_fat_cache[chosen];
    FAT_CACHE_REFILL_OR_RETURN(record,sector,-1);
    record->drive=(short)drive;record->sector=sector;record->dirty=0;record->hits=1;
    *buffer=record->buffer;return 0;
}
FT_FN(native_fs_next_cluster)
unsigned native_fs_next_cluster(int drive,unsigned raw)
{
    unsigned cluster=(ft_u16)raw;
    if(cluster<=1 || cluster>=native_fs_cluster_count+2u)return native_fs_end_cluster;
    if(native_fs_fat_kind==FS_FAT12_KIND){
        unsigned position=fat12_byte_index(cluster),sector=native_fs_first_fat+(position>>FS_FAT_SECTOR_BITS),offset=position&(FS_FAT_SECTOR_BYTES-1u);
        ft_u32 buffer;
        if(fat_buffer((short)drive,sector,&buffer))return native_fs_end_cluster;
        unsigned first=FT_B(buffer+offset);
        if(++offset==FS_FAT_SECTOR_BYTES){
            if(fat_buffer((short)drive,sector+1,&buffer))return native_fs_end_cluster;
            offset=0;
        }
        unsigned second=FT_B(buffer+offset);
        return (cluster&1)?((first>>4)|(second<<4)):first|((second&15)<<8);
    }
    ft_u32 buffer;unsigned sector=native_fs_first_fat+(cluster/FS_FAT16_ENTRIES);
    if(fat_buffer((short)drive,sector,&buffer))return native_fs_end_cluster;
    return *(const volatile ft_u16*)(buffer+2*(cluster&(FS_FAT16_ENTRIES-1u)));
}
