/* SPDX-License-Identifier: Apache-2.0
 * Complete original 02080D3A..02080EBA low-level format policy.
 * All NAND operations are the actual typed Init-produced callbacks.
 */
#include "native_fs_physical_state.h"
#include "native_fs_device_format.h"

static unsigned first_sector(unsigned block)
{
    unsigned shift=FS_SLOT(geometry).sector_shift_low&31u;
    while(shift>8u){block<<=8u;shift-=8u;}
    return block<<shift;
}

static int all_ff(const unsigned *words,unsigned count)
{
    while(count){
        if(*words++!=0xffffffffu)return 0;
        --count;
    }
    return 1;
}

FT_FN(native_fs_device_format)
int native_fs_device_format(ft_progress_callback callback)
{
    native_fs_device_format_frame frame;
    frame.callback=callback;
    native_runtime_memset((unsigned)frame.zero_spare,0,16);
    frame.reported=0;
    unsigned last=FS_SLOT(geometry).last_block;
    unsigned block=FS_SLOT(geometry).first_block;
    frame.block_count=last-block+1u;
    if(block<=last){
        do{
            int mark_bad=FS_SLOT(ops).erase_block(block)!=0;
            if(!mark_bad){
                unsigned sector=first_sector(block);
                frame.block_status=0;
                unsigned remaining=FS_SLOT(geometry).sectors_per_block;
                while(remaining){
                    if(FS_SLOT(ops).read_data(sector,(unsigned char *)frame.data)!=0){
                        frame.block_status=-1;
                        break;
                    }
                    if(!all_ff(frame.data,128))frame.block_status=-1;
                    /* Original CALL.D increments the sector before the real
                     * spare provider executes, even when data was not FF. */
                    unsigned spare_sector=sector++;
                    if(FS_SLOT(ops).read_spare(spare_sector,(unsigned char *)frame.data)!=0){
                        frame.block_status=-1;
                        break;
                    }
                    if(!all_ff(frame.data,4))frame.block_status=-1;
                    if(frame.block_status==-1)break;
                    --remaining;
                }
                mark_bad=frame.block_status==-1;
            }
            if(mark_bad){
                /* This original failure policy writes sixteen ZERO bytes;
                 * it is not the separate FFEE MarkRejected helper. */
                unsigned shift=FS_SLOT(geometry).sector_shift_low;
                native_fs_nand_program_proc program=FS_SLOT(ops).program_spare;
                shift&=31u;
                unsigned sector=block;
                while(shift>8u){sector<<=8u;shift-=8u;}
                (void)program(sector<<shift,frame.zero_spare);
            }
            if(frame.callback){
                unsigned relative=block-FS_SLOT(geometry).first_block;
                unsigned progress=native_runtime_signed_divide(relative*99u,frame.block_count);
                if(progress>frame.reported){
                    /* One threshold per block, not a jump to progress. */
                    unsigned next=frame.reported+1u;
                    frame.reported=next;
                    (void)frame.callback((int)next);
                }
            }
            ++block;
        }while(block<=FS_SLOT(geometry).last_block);
    }
    int result=native_fs_ScanPhysicalMap();
    if(frame.callback)(void)frame.callback(99);
    return result;
}
