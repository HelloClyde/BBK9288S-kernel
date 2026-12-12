/* SPDX-License-Identifier: Apache-2.0
 * Backwards FAT LFN entry assembly across at most three directory buffers.
 * Partial error exits retain the native ownership/dirty state.
 */
#include "fs_mutation_abi.h"

FT_FN(native_fs_write_lfn_entries)
int native_fs_write_lfn_entries(int drive,int root,volatile ft_lfn_cursor *cursor,ft_u32 buffer,ft_u32 name)
{
    drive=(short)drive;root=(signed char)root;
    struct buffer_record {ft_u32 buffer,key;} records[3]={{0,0},{0,0},{0,0}};
    unsigned current=cursor->current,offset=cursor->offset;
    records[0].buffer=buffer;records[0].key=current;
    unsigned count=1,index=0,ended=0;
    signed char ordinal=0;
    ft_u32 entry=buffer+offset;
    unsigned checksum=(ft_u8)native_fs_lfn_checksum(entry);
    for(;;){
        ordinal=(signed char)(ordinal+1);
        if(offset){offset-=32;entry-=32;}
        else{
            ft_u32 previous=native_runtime_malloc(root==1?512u:native_fs_cluster_bytes);
            if(!previous){native_fs_fat_errno=1;return -1;}
            if(root==1)--current;
            else current=cursor->previous;
            records[count].buffer=previous;records[count].key=current;
            count=(unsigned)(signed char)(count+1u);
            int status=root==1?native_fs_read_directory_sector(drive,current,previous):
                               native_fs_read_directory_cluster(drive,(ft_u16)current,previous);
            if((root==1?(int)(short)status:status)==-1){native_fs_fat_errno=197;return -1;}
            offset=(root==1?512u:native_fs_cluster_bytes)-32u;
            entry=previous+offset;
        }
        for(unsigned unit=0;unit<13;++unit){
            unsigned at=unit<5?1u+unit*2u:unit<11?14u+(unit-5u)*2u:28u+(unit-11u)*2u;
            unsigned ch=FT_B(name+index);
            if(ch){
                unsigned next=FT_B(name+index+1u);
                if(ch>128u && next){
                    FT_OUT(entry+at)=(ft_u8)native_fs_oem_pair_low(ch,next);
                    ch=FT_B(name+index);next=FT_B(name+index+1u);
                    FT_OUT(entry+at+1u)=(ft_u8)native_fs_oem_pair_high(ch,next);
                    index+=2;
                }else{
                    FT_OUT(entry+at)=(ft_u8)ch;++index;FT_OUT(entry+at+1u)=0;
                }
            }else if(!ended){
                FT_OUT(entry+at)=0;FT_OUT(entry+at+1u)=0;ended=1;
            }else{FT_OUT(entry+at)=255;FT_OUT(entry+at+1u)=255;}
        }
        FT_OUT(entry+11u)=15;FT_OUT(entry+12u)=0;FT_OUT(entry+13u)=(ft_u8)checksum;
        FT_OUT(entry+27u)=0;FT_OUT(entry+26u)=0;
        if(current==cursor->previous && offset==cursor->remaining){
            FT_OUT(entry)=(ft_u8)((unsigned)ordinal|0x40u);
            for(unsigned i=0;i<3;++i){
                unsigned key=records[i].key;
                if(!key)continue;
                int status=root==1?native_fs_write_directory_sector(drive,key,records[i].buffer):
                                   native_fs_write_directory_cluster(drive,(ft_u16)key,records[i].buffer);
                if((root==1?(int)(short)status:status)==-1){native_fs_fat_errno=198;return -1;}
                if(i)native_runtime_free(records[i].buffer);
            }
            return 0;
        }
        FT_OUT(entry)=(ft_u8)ordinal;
    }
}
