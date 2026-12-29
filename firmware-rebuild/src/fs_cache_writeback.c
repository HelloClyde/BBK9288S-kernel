/* SPDX-License-Identifier: Apache-2.0
 * Complete directory/cluster/FAT writeback, refresh and file-entry update.
 * Dirty tags must equal1; cache keys and victims intentionally retain the
 * original policies (including omitted drive checks and last-index ties).
 */
#include "native_fs_fat_errors.h"
#include "native_fs_fat_names.h"
#include "native_fs_stream_flags.h"
#include "fs_stream_abi.h"
_Static_assert(FS_STREAM_FIELD(nth_entry)==44 &&
               FS_STREAM_FIELD(subdirectory_cluster)==46 &&
               FS_STREAM_FIELD(nth_in_cluster)==48,"directory writeback location");
static void copy_sector_to(ft_u32 destination,ft_u32 source)
{
    for(unsigned i=0;i<256;++i)FA_H(destination+2*i)=FA_H(source+2*i);
}

FT_FN(native_fs_encode_directory_entry)
unsigned native_fs_encode_directory_entry(ft_u32 source,ft_u32 destination)
{
    unsigned i=0;
    while(i<FS_STEM_BYTES && FT_B(source+i)){FT_OUT(destination+i)=FT_B(source+i);++i;}
    for(;i<FS_STEM_BYTES;++i)FT_OUT(destination+i)=' ';
    i=0;
    while(i<FS_EXTENSION_BYTES && FT_B(source+FS_SHORT(extension)+i)){FT_OUT(destination+FS_SHORT(extension)+i)=FT_B(source+FS_SHORT(extension)+i);++i;}
    for(;i<FS_EXTENSION_BYTES;++i)FT_OUT(destination+FS_SHORT(extension)+i)=' ';
    FT_OUT(destination+FS_SHORT(attributes))=FT_B(source+FS_SHORT(attributes));
    for(i=0;i<FS_RESERVED_TO_WRITE_TIME;++i)FT_OUT(destination+FS_SHORT(reserved)+i)=FT_B(source+FS_SHORT(reserved)+i);
    FA_H(destination+FS_SHORT(write_time))=FA_H(source+FS_SHORT(write_time));
    FA_H(destination+FS_SHORT(write_date))=FA_H(source+FS_SHORT(write_date));
    FA_H(destination+FS_SHORT(first_cluster))=FA_H(source+FS_SHORT(first_cluster));
    FA_W(destination+FS_SHORT(file_size))=FA_W(source+FS_SHORT(file_size));
    if(FT_B(destination)==FS_FAT_DELETED)FT_OUT(destination)=FS_SHORT_E5_ESCAPE;
    return 5;
}

FT_FN(native_fs_write_directory_sector)
int native_fs_write_directory_sector(int drive,unsigned sector,ft_u32 source)
{
    for(unsigned i=0;i<8;++i){
        volatile ft_sector_record *p=&native_fs_sector_cache[i];
        if(p->sector==sector){copy_sector_to(p->buffer,source);p->dirty=1;p->hits+=1;return 0;}
    }
    unsigned minimum=~0u,victim=0;
    for(unsigned i=0;i<8;++i){
        volatile ft_sector_record *p=&native_fs_sector_cache[i];
        if(p->sector==0){copy_sector_to(p->buffer,source);p->drive=(short)drive;p->sector=sector;p->dirty=1;p->hits=1;return 0;}
        unsigned hits=p->hits;if(hits<=minimum){minimum=hits;victim=i;}
    }
    volatile ft_sector_record *p=&native_fs_sector_cache[victim];
    if(p->dirty==1 && native_fs_block_write(0,p->sector,1,p->buffer)==-1){native_fs_fat_errno=FS_FAT_WRITE_FAILED;return -1;}
    copy_sector_to(p->buffer,source);p->drive=(short)drive;p->sector=sector;p->dirty=1;p->hits=1;return 0;
}

FT_FN(native_fs_write_directory_cluster)
int native_fs_write_directory_cluster(int drive,unsigned cluster_word,ft_u32 source)
{
    unsigned cluster=(ft_u16)cluster_word;
    if(cluster>=(unsigned)native_fs_cluster_count+2u || cluster<=1u)return -1;
    volatile ft_cluster_record *bank=native_fs_cluster_cache[cluster&1u];
    for(unsigned i=0;i<2;++i){
        volatile ft_cluster_record *p=&bank[i];
        if(p->cluster==cluster){native_fs_dma_copy(p->buffer,source,native_fs_cluster_bytes);p->dirty=1;p->hits+=1;return 1;}
    }
    unsigned minimum=~0u,victim=0;
    for(unsigned i=0;i<2;++i){
        volatile ft_cluster_record *p=&bank[i];
        if(p->cluster==0){native_fs_dma_copy(p->buffer,source,native_fs_cluster_bytes);p->drive=(short)drive;p->cluster=cluster;p->dirty=1;p->hits=1;return 1;}
        unsigned hits=p->hits;if(hits<=minimum){minimum=hits;victim=i;}
    }
    volatile ft_cluster_record *p=&bank[victim];
    if(p->dirty==1){
        unsigned sector=native_fs_cluster_to_sector(0,p->cluster);
        if(native_fs_block_write(0,sector,native_fs_sectors_per_cluster,p->buffer)==-1){native_fs_fat_errno=FS_FAT_WRITE_FAILED;return -1;}
    }
    native_fs_dma_copy(p->buffer,source,native_fs_cluster_bytes);p->drive=(short)drive;p->cluster=cluster;p->dirty=1;p->hits=1;return 0;
}

FT_FN(native_fs_flush_clusters)
int native_fs_flush_clusters(void)
{
    for(unsigned bank=0;bank<2;++bank)for(unsigned i=0;i<2;++i){
        volatile ft_cluster_record *p=&native_fs_cluster_cache[bank][i];
        if(p->dirty==1){
            unsigned sector=native_fs_cluster_to_sector(p->drive,p->cluster);
            if(native_fs_block_write(0,sector,native_fs_sectors_per_cluster,p->buffer)==-1){native_fs_fat_errno=FS_FAT_WRITE_FAILED;return -1;}
            p->dirty=0;
        }
    }
    return 1;
}

FT_FN(native_fs_flush_FAT)
int native_fs_flush_FAT(void)
{
    for(unsigned i=0;i<8;++i){
        volatile ft_sector_record *p=&native_fs_fat_cache[i];
        if(p->dirty==1){
            int result=native_fs_block_write(0,p->sector,1,p->buffer);
            if(result!=-1 && native_fs_first_fat!=native_fs_second_fat)
                result=native_fs_block_write(0,p->sector+native_fs_sectors_per_fat,1,p->buffer);
            if(result==-1){native_fs_fat_errno=FS_FAT_WRITE_FAILED;return -1;}
            p->dirty=0;
        }
    }
    return 1;
}

FT_FN(native_fs_flush_directory_sectors)
int native_fs_flush_directory_sectors(void)
{
    for(unsigned i=0;i<8;++i){
        volatile ft_sector_record *p=&native_fs_sector_cache[i];
        if(p->dirty==1){
            if(native_fs_block_write(0,p->sector,1,p->buffer)==-1){native_fs_fat_errno=FS_FAT_WRITE_FAILED;return -1;}
            p->dirty=0;
        }
    }
    return 1;
}

FT_FN(native_fs_flush_cache_core)
int native_fs_flush_cache_core(void)
{
    native_fs_fat_errno=FS_FAT_OK;
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return -1;}
    int result=0;
    if(native_fs_flush_clusters()==-1)result+=1;
    if(native_fs_flush_FAT()==-1)result+=2;
    if(native_fs_flush_directory_sectors()==-1)result+=4;
    return result;
}

FT_FN(native_fs_reset_directory_cache)
int native_fs_reset_directory_cache(void)
{
    for(unsigned i=0;i<8;++i){volatile ft_sector_record *p=&native_fs_sector_cache[i];p->drive=-1;p->sector=0;p->hits=0;p->dirty=0;}
    return 0;
}
FT_FN(native_fs_reset_cluster_cache)
int native_fs_reset_cluster_cache(void)
{
    for(unsigned bank=0;bank<2;++bank)for(unsigned i=0;i<2;++i){volatile ft_cluster_record *p=&native_fs_cluster_cache[bank][i];p->drive=-1;p->cluster=0;p->hits=0;p->dirty=0;}
    return 0;
}
FT_FN(native_fs_reload_FAT_cache)
int native_fs_reload_FAT_cache(void)
{
    for(unsigned i=0;i<8;++i){
        volatile ft_sector_record *p=&native_fs_fat_cache[i];
        p->drive=0;p->sector=native_fs_first_fat+i;p->hits=0;p->dirty=0;
        if((short)native_fs_block_read(0,p->sector,1,p->buffer)==-1){native_fs_fat_errno=FS_FAT_READ_FAILED;return -1;}
    }
    return 0;
}

FT_FN(native_fs_refresh_cache)
int native_fs_refresh_cache(void)
{
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return -1;}
    native_fs_fat_errno=FS_FAT_OK;int result=0;
    if(native_fs_reset_cluster_cache()==-1)result+=1;
    if(native_fs_reload_FAT_cache()==-1)result+=2;
    if(native_fs_reset_directory_cache()==-1)result+=4;
    return result;
}

FT_FN(native_fs_update_file_entry)
int native_fs_update_file_entry(ft_fat_file *file)
{
    ft_u32 f=(ft_u32)file;
    int drive=(short)FS_FILE_VIEW(f).drive_bits;
    unsigned cluster=FS_FILE_VIEW(f).subdirectory_cluster;
    ft_u32 buffer=native_runtime_malloc(cluster?native_fs_cluster_bytes:FS_DIRECTORY_SECTOR_BYTES);
    if(!buffer){native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;}
    if(!cluster){
        native_fs_read_directory_sector(drive,FS_FILE_LANE(f,root_sector),buffer);
        native_fs_encode_directory_entry(f+FS_STREAM_FIELD(entry),
            buffer+(unsigned)FS_FILE_VIEW(f).nth_entry*FS_ENTRY_BYTES);
        native_fs_write_directory_sector(drive,FS_FILE_LANE(f,root_sector),buffer);
    }else{
        native_fs_read_directory_cluster(drive,FS_FILE_VIEW(f).subdirectory_cluster,buffer);
        native_fs_encode_directory_entry(f+FS_STREAM_FIELD(entry),
            buffer+(unsigned)FS_FILE_VIEW(f).nth_in_cluster*FS_ENTRY_BYTES);
        native_fs_write_directory_cluster(drive,FS_FILE_VIEW(f).subdirectory_cluster,buffer);
    }
    native_runtime_free(buffer);return 0;
}

FT_FN(native_fs_flush_cache)
int native_fs_flush_cache(void)
{
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return -1;}
    native_ros_twai_sem(ROS_SEM_FILESYSTEM,ROS_SEM_WAIT_FOREVER);int result=native_fs_flush_cache_core(),file_error=0;
    for(unsigned i=0;i<FS_OPEN_SLOTS;++i){
        ft_u32 file=native_fs_file_table[i];
        if(file && (FS_FILE_VIEW(file).flags&FS_STREAM_DIRTY) && native_fs_update_file_entry((ft_fat_file*)file)!=0)file_error=-2;
    }
    native_ros_sig_sem(ROS_SEM_FILESYSTEM);return result+file_error;
}
