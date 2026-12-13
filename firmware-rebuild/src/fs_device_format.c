/* SPDX-License-Identifier: Apache-2.0
 * Complete original 02080D3A..02080EBA low-level format policy.
 * All NAND operations are the actual typed Init-produced callbacks.
 */
#include "native_fs_device_format.h"
#define FORMAT_WORD(a) (*(volatile unsigned *)(a))
#define FORMAT_BYTE(a) (*(volatile unsigned char *)(a))
#define FORMAT_OPS (*(volatile native_fs_nand_operations *)0x2308b90u)

static unsigned first_sector(unsigned block)
{
    unsigned shift=FORMAT_BYTE(0x2308bc0u)&31u;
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
    unsigned last=FORMAT_WORD(0x2308bd0u);
    unsigned block=FORMAT_WORD(0x2308bccu);
    frame.block_count=last-block+1u;
    if(block<=last){
        do{
            int mark_bad=FORMAT_OPS.erase_block(block)!=0;
            if(!mark_bad){
                unsigned sector=first_sector(block);
                frame.block_status=0;
                unsigned remaining=FORMAT_WORD(0x2308bbcu);
                while(remaining){
                    if(FORMAT_OPS.read_data(sector,(unsigned char *)frame.data)!=0){
                        frame.block_status=-1;
                        break;
                    }
                    if(!all_ff(frame.data,128))frame.block_status=-1;
                    /* Original CALL.D increments the sector before the real
                     * spare provider executes, even when data was not FF. */
                    unsigned spare_sector=sector++;
                    if(FORMAT_OPS.read_spare(spare_sector,(unsigned char *)frame.data)!=0){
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
                unsigned shift=FORMAT_BYTE(0x2308bc0u);
                native_fs_nand_program_proc program=FORMAT_OPS.program_spare;
                shift&=31u;
                unsigned sector=block;
                while(shift>8u){sector<<=8u;shift-=8u;}
                (void)program(sector<<shift,frame.zero_spare);
            }
            if(frame.callback){
                unsigned relative=block-FORMAT_WORD(0x2308bccu);
                unsigned progress=native_runtime_signed_divide(relative*99u,frame.block_count);
                if(progress>frame.reported){
                    /* One threshold per block, not a jump to progress. */
                    unsigned next=frame.reported+1u;
                    frame.reported=next;
                    (void)frame.callback((int)next);
                }
            }
            ++block;
        }while(block<=FORMAT_WORD(0x2308bd0u));
    }
    int result=native_fs_ScanPhysicalMap();
    if(frame.callback)(void)frame.callback(99);
    return result;
}
