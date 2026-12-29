#include "native_fs_physical_state.h"
#include "native_fs_block_maps.h"
#include "usb_ram.h"
/* SPDX-License-Identifier: Apache-2.0 */
/* Complete original MapScan283. Every protocol call uses the freshly loaded
 * actual typed RAM slot. No old code addresses, result fixtures or FP casts. */
#include "native_fs_physical_init.h"
#define MAP_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#include "native_media_rom.h"
static __attribute__((always_inline)) inline unsigned first_sector(unsigned block)
{
    unsigned shift=FS_SLOT(geometry).sector_shift_low&31u;
    /* STD register shifts only encode <=8 faithfully; match original chunks. */
    while(shift>8u){block<<=8;shift-=8u;}
    return block<<shift;
}
MAP_FN(native_fs_ScanPhysicalMap)
int native_fs_ScanPhysicalMap(void)
{
    /* Shared with the volume layer. Cache the slot address only. */
    volatile unsigned *const sector_count=&FS_SLOT(device_sectors);
    native_fs_map_scan_frame f;
    f.free_blocks=0;f.mapped_blocks=0;*sector_count=0;
    unsigned length=FS_SLOT(geometry).block_limit<<1;
    (void)native_runtime_memset((unsigned)FS_REVERSE_MAP,0,length);
    length=FS_SLOT(geometry).block_limit<<1;
    (void)native_runtime_memset((unsigned)FS_FORWARD_MAP,f.free_blocks,length);
    unsigned block=FS_SLOT(geometry).first_block;
    while(block<=FS_SLOT(geometry).last_block){
        native_fs_nand_block_proc block_fn=FS_SLOT(ops).check_bad;
        if(block_fn(block)!=0){FS_PHYSICAL_SLOT(block)=FS_BLOCK_REJECTED;++block;continue;}
        f.first_sector=first_sector(block);
        native_fs_nand_read_proc read_fn=FS_SLOT(ops).read_spare;
        if(read_fn(f.first_sector,f.spare)!=0){FS_PHYSICAL_SLOT(block)=FS_BLOCK_REJECTED;++block;continue;}
        unsigned encoded=(unsigned)f.record.mapping.low|((unsigned)f.record.mapping.high<<8);
        unsigned mirror=(unsigned)f.record.mirror.low|((unsigned)f.record.mirror.high<<8);
        if(encoded!=mirror || f.record.scan_guard[0]!=255u || f.record.scan_guard[1]!=255u){
            FS_PHYSICAL_SLOT(block)=FS_BLOCK_REJECTED;++block;continue;
        }
        FS_PHYSICAL_SLOT(block)=(unsigned short)encoded;
        if(encoded==FS_BLOCK_FREE){++f.free_blocks;++block;continue;}
        if(native_fs_CheckBlockParity(encoded)!=0){
            block_fn=FS_SLOT(ops).erase_block;
            int erase_result=block_fn(block);
            if(erase_result==0){
                block_fn=FS_SLOT(ops).check_blank;
                if(block_fn(block)==0){FS_PHYSICAL_SLOT(block)=FS_BLOCK_FREE;++f.free_blocks;++block;continue;}
                FS_PHYSICAL_SLOT(block)=FS_BLOCK_REJECTED;
            }
            /* Original failure branch writes marker first only after a
             * successful erase followed by failed blank check. The other
             * branch programs spare first; the calls can observe this map. */
            (void)native_runtime_memset((unsigned)f.spare,0,sizeof(f.record));
            native_fs_nand_program_proc reject_fn=FS_SLOT(ops).program_spare;
            (void)reject_fn(f.first_sector,f.spare);
            if(erase_result!=0)FS_PHYSICAL_SLOT(block)=FS_BLOCK_REJECTED;
            ++block;continue;
        }
        if(encoded==FS_BLOCK_REJECTED){++block;continue;}
        if(FS_PARITY_SLOT(encoded)==0){FS_PARITY_SLOT(encoded)=(unsigned short)block;++f.mapped_blocks;++block;continue;}
        unsigned offset=0,damaged=0;
        while(offset<FS_SLOT(geometry).sectors_per_block){
            read_fn=FS_SLOT(ops).read_spare;
            (void)read_fn(f.first_sector+offset,f.spare);
            unsigned flag=f.record.page_state;
            if(flag!=255u && flag!=0){damaged=1;break;}
            ++offset;
        }
        unsigned reclaim;
        if(damaged)reclaim=block;
        else{reclaim=FS_PARITY_SLOT(encoded);FS_PARITY_SLOT(encoded)=(unsigned short)block;}
        block_fn=FS_SLOT(ops).erase_block;
        if(block_fn(reclaim)==0){FS_PHYSICAL_SLOT(reclaim)=FS_BLOCK_FREE;++f.free_blocks;++block;continue;}
        (void)native_runtime_memset((unsigned)f.spare,0,sizeof(f.record));
        native_fs_nand_program_proc program_fn=FS_SLOT(ops).program_spare;
        unsigned sector=first_sector(reclaim);
        (void)program_fn(sector,f.spare);
        FS_PHYSICAL_SLOT(reclaim)=FS_BLOCK_REJECTED;++block;
    }
    FS_SLOT(cursor)=(unsigned short)FS_SLOT(geometry).first_block_low;
    unsigned cursor=FS_SLOT(geometry).last_block;
    if(cursor>=FS_SLOT(geometry).first_block){
        if(FS_PHYSICAL_SLOT(cursor)!=FS_BLOCK_FREE){
            --cursor;
            while(cursor>=FS_SLOT(geometry).first_block){
                unsigned value=FS_PHYSICAL_SLOT(cursor);
                --cursor; /* JRNE.D delay, also on equality. */
                if(value==FS_BLOCK_FREE){++cursor;break;}
            }
        }
        while(cursor>=FS_SLOT(geometry).first_block){
            unsigned value=FS_PHYSICAL_SLOT(cursor);
            --cursor; /* JRUGT.D delay, also on final non-marker. */
            if(value<=(FS_BLOCK_REJECTED-1u)){++cursor;FS_SLOT(cursor)=(unsigned short)(cursor+1u);break;}
        }
    }
    unsigned total=f.mapped_blocks+f.free_blocks;
    *sector_count=total;
    if(total>39u)*sector_count=total-40u;
    unsigned capacity=*sector_count;
    capacity=first_sector(capacity);*sector_count=capacity;
    native_usb_storage_device=0;
    native_usb_media_sector_size=512;
    USB_DEVICE.media_capacity=capacity;
    /* Only the address is passed on. The record following the geometry
     * table is four bytes long, with no proven reader or payload format. */
    USB_DEVICE.media_table=(unsigned)native_scan_anchor_bytes;
    return 0;
}
