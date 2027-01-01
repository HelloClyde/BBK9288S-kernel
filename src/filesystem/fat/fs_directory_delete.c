/* SPDX-License-Identifier: Apache-2.0
 * Actual directory entry deletion and empty-cluster/FAT reconnection policy.
 */
#include "native_fs_name_workspace.h"
#include "fs_directory_mutation_abi.h"

FT_FN(native_fs_directory_chain_empty)
int native_fs_directory_chain_empty(int drive,unsigned raw_cluster,ft_u32 buffer)
{
    unsigned cluster=(ft_u16)raw_cluster;drive=(short)drive;
    if(cluster>=native_fs_end_cluster)return 1;
    for(;;){
        unsigned next=(ft_u16)native_fs_next_cluster(drive,cluster);
        native_fs_read_directory_cluster(drive,cluster,buffer);
        unsigned bytes=native_fs_cluster_bytes;
        for(unsigned offset=0;offset<bytes;offset+=FS_ENTRY_BYTES){
            unsigned first=FT_B(buffer+offset);
            if(first && first!='.' && first!=FS_FAT_DELETED)return 0;
        }
        if(next>=native_fs_end_cluster)return 1;
        cluster=next;
    }
}

FT_FN(native_fs_mark_directory_entry_deleted)
int native_fs_mark_directory_entry_deleted(int drive,unsigned raw_cluster,unsigned raw_index,ft_u32 buffer)
{
    drive=(short)drive;unsigned cluster=(ft_u16)raw_cluster,index=(ft_u16)raw_index;
    native_fs_read_directory_cluster(drive,cluster,buffer);
    FT_OUT(buffer+(int)(short)(index*FS_ENTRY_BYTES))=FS_FAT_DELETED;
    return native_fs_write_directory_cluster(drive,cluster,buffer);
}

FT_FN(native_fs_prune_empty_directory_cluster)
void native_fs_prune_empty_directory_cluster(int drive,unsigned raw_cluster)
{
    drive=(short)drive;unsigned cluster=(ft_u16)raw_cluster;
    ft_u32 buffer=native_runtime_malloc(native_fs_cluster_bytes);
    if(!buffer)return;
    if(native_fs_read_directory_cluster(drive,cluster,buffer)==-1)goto done;
    unsigned bytes=native_fs_cluster_bytes;
    for(ft_u16 offset=0;offset<bytes;offset=(ft_u16)(offset+FS_ENTRY_BYTES)){
        unsigned first=FT_B(buffer+offset);
        if(first && first!=FS_FAT_DELETED)goto done;
    }
    unsigned previous=cluster;
    for(ft_u16 candidate=2;(int)candidate<(int)native_fs_cluster_count+2;candidate=(ft_u16)(candidate+1u)){
        if((ft_u16)native_fs_next_cluster(drive,candidate)==cluster){previous=candidate;break;}
    }
    unsigned next=(ft_u16)native_fs_next_cluster(drive,cluster);
    native_fs_set_next_cluster(drive,cluster,0);
    native_fs_set_next_cluster(drive,previous,next);
done:
    native_runtime_free(buffer);
}

FT_FN(native_fs_delete_lfn_entries)
int native_fs_delete_lfn_entries(int drive,int root,volatile ft_lfn_cursor *where,ft_u32 buffer)
{
    drive=(short)drive;root=(signed char)root;
    unsigned current=where->current,offset=where->offset;
    if(root==1){
        for(;;){
            FT_OUT(buffer+offset)=FS_FAT_DELETED;
            if(current==where->previous && offset==where->remaining)
                return (short)native_fs_write_directory_sector(drive,current,buffer)==-1?-1:1;
            if(!offset){
                if((short)native_fs_write_directory_sector(drive,current,buffer)==-1)return -1;
                --current;
                if((short)native_fs_read_directory_sector(drive,current,buffer)==-1)return -1;
                offset=FS_ROOT_LAST_SLOT_OFFSET;
            }else offset-=FS_ENTRY_BYTES;
        }
    }
    if(native_fs_read_directory_cluster(drive,(ft_u16)current,buffer)==-1)return -1;
    for(;;){
        FT_OUT(buffer+offset)=FS_FAT_DELETED;
        if(current==where->previous && offset==where->remaining){
            if(native_fs_write_directory_cluster(drive,(ft_u16)current,buffer)==-1)return -1;
            native_fs_prune_empty_directory_cluster(drive,(ft_u16)current);
            return 1;
        }
        if(!offset){
            if(native_fs_write_directory_cluster(drive,(ft_u16)current,buffer)==-1)return -1;
            native_fs_prune_empty_directory_cluster(drive,(ft_u16)current);
            current=where->previous;
            if(native_fs_read_directory_cluster(drive,(ft_u16)current,buffer)==-1)return -1;
            offset=native_fs_cluster_bytes;
        }
        offset-=FS_ENTRY_BYTES;
    }
}
