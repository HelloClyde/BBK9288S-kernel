/* SPDX-License-Identifier: Apache-2.0 - raw FAT entry and reverse LFN chain. */
#include "fs_traversal_abi.h"
FT_FN(native_fs_lfn_checksum)
unsigned native_fs_lfn_checksum(ft_u32 entry)
{
    unsigned sum=0;
    for(unsigned i=0;i<11;++i)sum=(((sum&1)?128:0)+(sum>>1)+FT_B(entry+i))&255;
    return sum;
}
FT_FN(native_fs_decode_directory_entry)
unsigned native_fs_decode_directory_entry(ft_u32 source,ft_u32 target)
{
    for(unsigned i=0;i<8;++i)FT_OUT(target+i)=FT_B(source+i);
    for(unsigned i=0;i<3;++i)FT_OUT(target+8+i)=FT_B(source+8+i);
    FT_OUT(target+11)=FT_B(source+11);
    for(unsigned i=0;i<10;++i)FT_OUT(target+12+i)=FT_B(source+12+i);
    *(volatile ft_u16*)(target+22)=*(const volatile ft_u16*)(source+22);
    *(volatile ft_u16*)(target+24)=*(const volatile ft_u16*)(source+24);
    *(volatile ft_u16*)(target+26)=*(const volatile ft_u16*)(source+26);
    *(volatile ft_u32*)(target+28)=*(const volatile ft_u32*)(source+28);
    unsigned first=FT_B(target);if(first==5){first=0xe5;FT_OUT(target)=first;}return first;
}
FT_FN(native_fs_lfn_materialize)
int native_fs_lfn_materialize(int drive,int raw_mode,volatile ft_lfn_cursor *cursor,ft_u32 entry,ft_u32 output)
{
    ft_u32 offset=cursor->offset,previous=cursor->previous;
    cursor->previous=cursor->current;
    unsigned checksum=native_fs_lfn_checksum(entry)&255;
    ft_u32 buffer=0;unsigned used=0;int ordinal=0;
    for(;;){
        ordinal=(signed char)(ordinal+1);
        if(offset){offset-=32;entry-=32;}
        else{
            if(!previous){if(buffer)native_runtime_free(buffer);return -1;}
            cursor->previous=previous;
            if((signed char)raw_mode==1){
                offset=480;
                if(!buffer){
                    buffer=native_runtime_malloc(512);
                    if(!buffer)goto no_memory;
                }
                native_fs_read_directory_sector((short)drive,previous,buffer);
                entry=buffer+480;--previous;
            }else{
                offset=native_fs_cluster_bytes-32u;
                /* Native allocates afresh on every cluster boundary. */
                buffer=native_runtime_malloc(native_fs_cluster_bytes);
                if(!buffer)goto no_memory;
                native_fs_read_directory_cluster((short)drive,(ft_u16)previous,buffer);
                entry=buffer+native_fs_cluster_bytes-32;
            }
        }
        if((FT_B(entry)&63)!=(unsigned)ordinal || (FT_B(entry+11)&15)!=15 || FT_B(entry+13)!=checksum){
            if(buffer)native_runtime_free(buffer);
            cursor->previous=0;cursor->remaining=0;return ordinal==1?0:-1;
        }
        for(unsigned i=0;i<10;++i)FT_OUT(output+used++)=FT_B(entry+1+i);
        for(unsigned i=0;i<12;++i)FT_OUT(output+used++)=FT_B(entry+14+i);
        for(unsigned i=0;i<4;++i)FT_OUT(output+used++)=FT_B(entry+28+i);
        if(FT_B(entry)&64){
            if(buffer)native_runtime_free(buffer);
            cursor->remaining=offset;FT_OUT(output+used++)=0;FT_OUT(output+used)=0;return 1;
        }
        if(used>519){
            if(buffer)native_runtime_free(buffer);
            cursor->previous=0;cursor->remaining=0;return -1;
        }
    }
no_memory:
    native_fs_fat_errno=1;cursor->previous=0;cursor->remaining=0;return -2;
}
