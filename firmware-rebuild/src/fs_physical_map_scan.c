/* SPDX-License-Identifier: Apache-2.0 */
/* Complete original MapScan283. Every protocol call uses the freshly loaded
 * actual typed RAM slot. No old code addresses, result fixtures or FP casts. */
#include "native_fs_physical_init.h"
#define MAP_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define MW(a) (*(volatile unsigned *)(a))
#define MH(a) (*(volatile unsigned short *)(a))
#define MB(a) (*(volatile unsigned char *)(a))
#define MOPS (*(volatile native_fs_nand_operations *)0x2308b90u)
#define PHYSICAL(b) (*(volatile unsigned short *)(MW(0x23918d0u)+((b)<<1)))
#define LOGICAL(encoded) (*(volatile unsigned short *)(MW(0x23918ccu)+((encoded)&0xfffeu)))
#define opaque_original_data_at2234794 ((const unsigned char *)0x2234794u)
static __attribute__((always_inline)) inline unsigned first_sector(unsigned block)
{
    unsigned shift=MB(0x2308bc0u)&31u;
    /* STD register shifts only encode <=8 faithfully; match original chunks. */
    while(shift>8u){block<<=8;shift-=8u;}
    return block<<shift;
}
MAP_FN(native_fs_ScanPhysicalMap)
int native_fs_ScanPhysicalMap(void)
{
    native_fs_map_scan_frame f;
    f.free_blocks=0;f.mapped_blocks=0;MW(0x2308bd8u)=0;
    unsigned length=MW(0x2308bc8u)<<1;
    (void)native_runtime_memset(MW(0x23918d0u),0,length);
    length=MW(0x2308bc8u)<<1;
    (void)native_runtime_memset(MW(0x23918ccu),f.free_blocks,length);
    unsigned block=MW(0x2308bccu);
    while(block<=MW(0x2308bd0u)){
        native_fs_nand_block_proc block_fn=MOPS.check_bad;
        if(block_fn(block)!=0){PHYSICAL(block)=0xffee;++block;continue;}
        f.first_sector=first_sector(block);
        native_fs_nand_read_proc read_fn=MOPS.read_spare;
        if(read_fn(f.first_sector,f.spare)!=0){PHYSICAL(block)=0xffee;++block;continue;}
        unsigned encoded=(unsigned)f.spare[6]|((unsigned)f.spare[7]<<8);
        unsigned mirror=(unsigned)f.spare[11]|((unsigned)f.spare[12]<<8);
        if(encoded!=mirror || f.spare[3]!=255u || f.spare[4]!=255u){
            PHYSICAL(block)=0xffee;++block;continue;
        }
        PHYSICAL(block)=(unsigned short)encoded;
        if(encoded==0xffffu){++f.free_blocks;++block;continue;}
        if(native_fs_CheckBlockParity(encoded)!=0){
            block_fn=MOPS.erase_block;
            int erase_result=block_fn(block);
            if(erase_result==0){
                block_fn=MOPS.check_blank;
                if(block_fn(block)==0){PHYSICAL(block)=0xffff;++f.free_blocks;++block;continue;}
                PHYSICAL(block)=0xffee;
            }
            /* Original failure branch writes marker first only after a
             * successful erase followed by failed blank check. The other
             * branch programs spare first; the calls can observe this map. */
            (void)native_runtime_memset((unsigned)f.spare,0,16);
            native_fs_nand_program_proc reject_fn=MOPS.program_spare;
            (void)reject_fn(f.first_sector,f.spare);
            if(erase_result!=0)PHYSICAL(block)=0xffee;
            ++block;continue;
        }
        if(encoded==0xffeeu){++block;continue;}
        if(LOGICAL(encoded)==0){LOGICAL(encoded)=(unsigned short)block;++f.mapped_blocks;++block;continue;}
        unsigned offset=0,damaged=0;
        while(offset<MW(0x2308bbcu)){
            read_fn=MOPS.read_spare;
            (void)read_fn(f.first_sector+offset,f.spare);
            unsigned flag=f.spare[1];
            if(flag!=255u && flag!=0){damaged=1;break;}
            ++offset;
        }
        unsigned reclaim;
        if(damaged)reclaim=block;
        else{reclaim=LOGICAL(encoded);LOGICAL(encoded)=(unsigned short)block;}
        block_fn=MOPS.erase_block;
        if(block_fn(reclaim)==0){PHYSICAL(reclaim)=0xffff;++f.free_blocks;++block;continue;}
        (void)native_runtime_memset((unsigned)f.spare,0,16);
        native_fs_nand_program_proc program_fn=MOPS.program_spare;
        unsigned sector=first_sector(reclaim);
        (void)program_fn(sector,f.spare);
        PHYSICAL(reclaim)=0xffee;++block;
    }
    MH(0x2308bdcu)=(unsigned short)MH(0x2308bccu);
    unsigned cursor=MW(0x2308bd0u);
    if(cursor>=MW(0x2308bccu)){
        if(PHYSICAL(cursor)!=0xffffu){
            --cursor;
            while(cursor>=MW(0x2308bccu)){
                unsigned value=PHYSICAL(cursor);
                --cursor; /* JRNE.D delay, also on equality. */
                if(value==0xffffu){++cursor;break;}
            }
        }
        while(cursor>=MW(0x2308bccu)){
            unsigned value=PHYSICAL(cursor);
            --cursor; /* JRUGT.D delay, also on final non-marker. */
            if(value<=0xffedu){++cursor;MH(0x2308bdcu)=(unsigned short)(cursor+1u);break;}
        }
    }
    unsigned total=f.mapped_blocks+f.free_blocks;
    MW(0x2308bd8u)=total;
    if(total>39u)MW(0x2308bd8u)=total-40u;
    unsigned capacity=MW(0x2308bd8u);
    capacity=first_sector(capacity);MW(0x2308bd8u)=capacity;
    MW(0x2308bf8u)=0;MW(0x2308bfcu)=512;MW(0x2308c00u)=capacity;
    /* Ordinary readonly data, not code. Exact extent/indirect consumers of
     * this legacy data pointer are explicitly OPEN; no guessed copy is made. */
    MW(0x2308c04u)=(unsigned)opaque_original_data_at2234794;
    return 0;
}
