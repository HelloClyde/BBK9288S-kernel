/* Full original cursor allocation and rejection policies, no hardware stubs. */
#include "native_fs_spare.h"
#include "native_fs_physical_state.h"
#include "native_fs_block_maps.h"
#include "native_fs_physical_write.h"
#define FTL_FN(n) __attribute__((noinline,used,section(".c_" #n)))
static __attribute__((always_inline)) inline void advance_cursor(unsigned cursor)
{
    unsigned next;
    if(FS_SLOT(geometry).last_block==cursor)next=FS_SLOT(geometry).first_block_low;
    else next=(unsigned)FS_SLOT(cursor)+1u;
    FS_SLOT(cursor)=(unsigned short)next;
}
FTL_FN(native_fs_FindFreePhysicalBlock)
unsigned native_fs_FindFreePhysicalBlock(unsigned old_block)
{
    unsigned start=FS_SLOT(cursor);
    native_fs_ftl_copyback_proc copy=FS_SLOT(ops).copy_back;
    if(copy&&old_block){
        unsigned plane=old_block&FS_SLOT(geometry).plane_mask;
        do{
            unsigned cursor=FS_SLOT(cursor);
            unsigned mask=FS_SLOT(geometry).plane_mask;
            if((cursor&mask)==plane){
                native_fs_block_map inverse=FS_REVERSE_MAP;
                if(FS_MAP_ENTRY(inverse,cursor)==FS_BLOCK_FREE){
                    native_fs_ftl_block_proc blank=FS_SLOT(ops).check_blank;
                    if(blank(cursor)==0){
                        unsigned found=FS_SLOT(cursor);
                        advance_cursor(found);
                        return found|FS_COPYBACK_PLANE_TAG;
                    }
                    cursor=FS_SLOT(cursor);
                    inverse=FS_REVERSE_MAP;
                    FS_MAP_ENTRY(inverse,cursor)=FS_BLOCK_REJECTED;
                }
            }
            advance_cursor(FS_SLOT(cursor));
        }while(start!=(unsigned)FS_SLOT(cursor));
        start=FS_SLOT(cursor);
    }
    do{
        unsigned cursor=FS_SLOT(cursor);
        native_fs_block_map inverse=FS_REVERSE_MAP;
        if(FS_MAP_ENTRY(inverse,cursor)==FS_BLOCK_FREE){
            native_fs_ftl_block_proc blank=FS_SLOT(ops).check_blank;
            if(blank(cursor)==0){
                unsigned found=FS_SLOT(cursor);
                advance_cursor(found);
                return found;
            }
            cursor=FS_SLOT(cursor);
            inverse=FS_REVERSE_MAP;
            FS_MAP_ENTRY(inverse,cursor)=FS_BLOCK_REJECTED;
        }
        advance_cursor(FS_SLOT(cursor));
    }while(start!=(unsigned)FS_SLOT(cursor));
    return FS_ALLOCATION_FAILED;
}
FTL_FN(native_fs_MarkRejectedPhysicalBlock)
int native_fs_MarkRejectedPhysicalBlock(unsigned block)
{
    native_fs_block_map inverse=(native_fs_block_map)native_boot_ram_storage.physical_map;
    FS_MAP_ENTRY(inverse,block)=FS_BLOCK_REJECTED;
    native_fs_spare spare;
    (void)native_runtime_memset((unsigned)spare.raw,0,sizeof(spare));
    unsigned shift=FS_SLOT(geometry).sector_shift_low&31u;
    native_fs_ftl_program_proc program=FS_SLOT(ops).program_spare;
    return program(block<<shift,spare.raw)==0?0:-1;
}
