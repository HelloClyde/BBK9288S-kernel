/* SPDX-License-Identifier: Apache-2.0
 * Native directory sector and parity-banked cluster read caches. */
#include "native_fs_fat_errors.h"
#include "fs_traversal_abi.h"
static inline void copy_sector_to(ft_u32 target,volatile ft_sector_record *record)
{
    for(unsigned i=0;i<256;++i){
        ft_u32 source=record->buffer;
        *(volatile ft_u16*)(target+2*i)=*(const volatile ft_u16*)(source+2*i);
    }
}
static inline void copy_sector_from(volatile ft_sector_record *record,ft_u32 source)
{
    for(unsigned i=0;i<256;++i){
        ft_u32 target=record->buffer;
        *(volatile ft_u16*)(target+2*i)=*(const volatile ft_u16*)(source+2*i);
    }
}
FT_FN(native_fs_read_directory_sector)
int native_fs_read_directory_sector(int drive,unsigned sector,ft_u32 output)
{
    for(unsigned i=0;i<8;++i)if(native_fs_sector_cache[i].sector==sector){
        copy_sector_to(output,&native_fs_sector_cache[i]);
        native_fs_sector_cache[i].hits+=1;return 0;
    }
    if(native_fs_block_read(0,sector,1,output)==-1){native_fs_fat_errno=FS_FAT_READ_FAILED;return -1;}
    unsigned chosen=0,least=~0u;
    for(unsigned i=0;i<8;++i){
        volatile ft_sector_record *record=&native_fs_sector_cache[i];
        if(record->sector==0){
            copy_sector_from(record,output);record->drive=(short)drive;
            record->sector=sector;record->dirty=0;record->hits=1;return 0;
        }
        if(record->hits<=least){least=record->hits;chosen=i;}
    }
    volatile ft_sector_record *record=&native_fs_sector_cache[chosen];
    if(record->dirty==1 && native_fs_block_write(0,record->sector,1,record->buffer)==-1){
        native_fs_fat_errno=FS_FAT_WRITE_FAILED;return -1;
    }
    copy_sector_from(record,output);record->drive=(short)drive;
    record->sector=sector;record->dirty=0;record->hits=1;return 0;
}
FT_FN(native_fs_cluster_to_sector)
unsigned native_fs_cluster_to_sector(int drive,unsigned cluster)
{
    (void)drive;return (((ft_u16)cluster-2u)*native_fs_sectors_per_cluster)+native_fs_first_data_sector;
}
FT_FN(native_fs_read_directory_cluster)
int native_fs_read_directory_cluster(int drive,unsigned raw,ft_u32 output)
{
    unsigned cluster=(ft_u16)raw;
    if(cluster>=native_fs_cluster_count+2u || cluster<=1)return -1;
    unsigned bank=cluster&1;
    for(unsigned i=0;i<2;++i){
        volatile ft_cluster_record *record=&native_fs_cluster_cache[bank][i];
        if(record->cluster!=cluster)continue;
        native_fs_dma_copy(output,record->buffer,native_fs_cluster_bytes);
        record->hits+=1;return 1;
    }
    unsigned first=native_fs_cluster_to_sector((short)drive,cluster);
    if(native_fs_block_read(0,first,native_fs_sectors_per_cluster,output)==-1){native_fs_fat_errno=FS_FAT_READ_FAILED;return -1;}
    unsigned chosen=0,least=~0u;
    for(unsigned i=0;i<2;++i){
        volatile ft_cluster_record *record=&native_fs_cluster_cache[bank][i];
        if(record->cluster==0){
            native_fs_dma_copy(record->buffer,output,native_fs_cluster_bytes);
            record->drive=(short)drive;record->cluster=cluster;record->dirty=0;record->hits=1;return 1;
        }
        if(record->hits<=least){least=record->hits;chosen=i;}
    }
    volatile ft_cluster_record *record=&native_fs_cluster_cache[bank][chosen];
    if(record->dirty==1){
        first=native_fs_cluster_to_sector(0,record->cluster);
        if(native_fs_block_write(0,first,native_fs_sectors_per_cluster,record->buffer)==-1){native_fs_fat_errno=FS_FAT_WRITE_FAILED;return -1;}
    }
    native_fs_dma_copy(record->buffer,output,native_fs_cluster_bytes);
    record->drive=(short)drive;record->cluster=cluster;
    /* Replacement returns0; both insertion paths store hits1/dirty0. */
    record->dirty=0;record->hits=1;return 0;
}
