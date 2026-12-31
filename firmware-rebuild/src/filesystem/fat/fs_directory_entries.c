/* SPDX-License-Identifier: Apache-2.0 - raw FAT entry and reverse LFN chain. */
#include "native_fs_fat_errors.h"
#include "native_fs_name_workspace.h"
#include "fs_traversal_abi.h"
FT_FN(native_fs_lfn_checksum)
unsigned native_fs_lfn_checksum(ft_u32 entry)
{
    unsigned sum=0;
    for(unsigned i=0;i<FS_SHORT_NAME_BYTES;++i)sum=(((sum&1)?128:0)+(sum>>1)+FT_B(entry+i))&255;
    return sum;
}
FT_FN(native_fs_decode_directory_entry)
unsigned native_fs_decode_directory_entry(ft_u32 source,ft_u32 target)
{
    for(unsigned i=0;i<FS_STEM_BYTES;++i)FT_OUT(target+i)=FT_B(source+i);
    for(unsigned i=0;i<FS_EXTENSION_BYTES;++i)FT_OUT(target+FS_SHORT(extension)+i)=FT_B(source+FS_SHORT(extension)+i);
    FT_OUT(target+FS_SHORT(attributes))=FT_B(source+FS_SHORT(attributes));
    for(unsigned i=0;i<FS_RESERVED_TO_WRITE_TIME;++i)FT_OUT(target+FS_SHORT(reserved)+i)=FT_B(source+FS_SHORT(reserved)+i);
    *(volatile ft_u16*)(target+FS_SHORT(write_time))=*(const volatile ft_u16*)(source+FS_SHORT(write_time));
    *(volatile ft_u16*)(target+FS_SHORT(write_date))=*(const volatile ft_u16*)(source+FS_SHORT(write_date));
    *(volatile ft_u16*)(target+FS_SHORT(first_cluster))=*(const volatile ft_u16*)(source+FS_SHORT(first_cluster));
    *(volatile ft_u32*)(target+FS_SHORT(file_size))=*(const volatile ft_u32*)(source+FS_SHORT(file_size));
    unsigned first=FT_B(target);if(first==FS_SHORT_E5_ESCAPE){first=FS_FAT_DELETED;FT_OUT(target)=first;}return first;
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
        if(offset){offset-=FS_ENTRY_BYTES;entry-=FS_ENTRY_BYTES;}
        else{
            if(!previous){if(buffer)native_runtime_free(buffer);return -1;}
            cursor->previous=previous;
            if((signed char)raw_mode==1){
                offset=FS_ROOT_LAST_SLOT_OFFSET;
                if(!buffer){
                    buffer=native_runtime_malloc(FS_DIRECTORY_SECTOR_BYTES);
                    if(!buffer)goto no_memory;
                }
                native_fs_read_directory_sector((short)drive,previous,buffer);
                entry=buffer+FS_ROOT_LAST_SLOT_OFFSET;--previous;
            }else{
                offset=native_fs_cluster_bytes-(unsigned)FS_ENTRY_BYTES;
                /* Native allocates afresh on every cluster boundary. */
                buffer=native_runtime_malloc(native_fs_cluster_bytes);
                if(!buffer)goto no_memory;
                native_fs_read_directory_cluster((short)drive,(ft_u16)previous,buffer);
                entry=buffer+native_fs_cluster_bytes-FS_ENTRY_BYTES;
            }
        }
        if((FT_B(entry)&FS_LFN_MASK)!=(unsigned)ordinal || (FT_B(entry+FS_LONG(attributes))&FS_LFN_ATTRIBUTES)!=FS_LFN_ATTRIBUTES || FT_B(entry+FS_LONG(checksum))!=checksum){
            if(buffer)native_runtime_free(buffer);
            cursor->previous=0;cursor->remaining=0;return ordinal==1?0:-1;
        }
        for(unsigned i=0;i<FS_LFN_FIRST_BYTES;++i)FT_OUT(output+used++)=FT_B(entry+FS_LONG(first)+i);
        for(unsigned i=0;i<FS_LFN_MIDDLE_BYTES;++i)FT_OUT(output+used++)=FT_B(entry+FS_LONG(middle)+i);
        for(unsigned i=0;i<FS_LFN_LAST_BYTES;++i)FT_OUT(output+used++)=FT_B(entry+FS_LONG(last)+i);
        if(FT_B(entry)&FS_LFN_LAST){
            if(buffer)native_runtime_free(buffer);
            cursor->remaining=offset;FT_OUT(output+used++)=0;FT_OUT(output+used)=0;return 1;
        }
        if(used>FS_NAME_LAST_BYTE){
            if(buffer)native_runtime_free(buffer);
            cursor->previous=0;cursor->remaining=0;return -1;
        }
    }
no_memory:
    native_fs_fat_errno=FS_FAT_NO_MEMORY;cursor->previous=0;cursor->remaining=0;return -2;
}
