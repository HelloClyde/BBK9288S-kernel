/* SPDX-License-Identifier: Apache-2.0
 * Complete original block-loop policies, including retry and prefix quirks.
 * Physical NAND providers remain explicit ordinary, typed OPEN dependencies.
 */
#include "native_fs_block_dispatch.h"
#define LOCK_BYPASS 0x2308be0u
#define PREFIX_POLICY 0x2308be8u
#define BLOCK_SECTORS 0x2308bbcu
#define BLOCK_SHIFT 0x2308bc0u

static void release_if_required(void)
{
    /* The original reloads this word on exit; do not cache lock ownership. */
    if(!BLOCK_WORD(LOCK_BYPASS))(void)native_ros_sig_sem(2);
}

static int write_fixed_range(unsigned first,unsigned last,ft_u32 input)
{
    for(unsigned attempt=0;attempt<3u;++attempt)
        if(native_fs_WritePhysicalRange(first,last,input)==0)return 0;
    return -1;
}

static int write_current_block(unsigned first,ft_u32 input)
{
    for(unsigned attempt=0;attempt<3u;++attempt){
        /* The original reloads geometry inside each retry. */
        unsigned last=first+BLOCK_WORD(BLOCK_SECTORS)-1u;
        if(native_fs_WritePhysicalRange(first,last,input)==0)return 0;
    }
    return -1;
}

BLOCK_FN(native_fs_block_read)
int native_fs_block_read(unsigned drive,unsigned sector,unsigned count,ft_u32 output)
{
    (void)drive; /* R6 is overwritten; this entry has no drive dispatch. */
    if(!count)return 0;
    if(!BLOCK_WORD(LOCK_BYPASS))(void)native_ros_twai_sem(2,-1);
    int status=0;
    do{
        /* Failure is exactly -1; later sectors are still attempted. */
        if(native_fs_ReadPhysicalSector(sector,output)==-1)status=-1;
        output+=512u;++sector;
    }while(--count);
    release_if_required();
    return status;
}

BLOCK_FN(native_fs_block_write)
int native_fs_block_write(unsigned drive,unsigned sector,unsigned count,ft_u32 input)
{
    (void)drive;
    if(!count)return 0;
    /* Original EXT+cmp imm19 is sign-extended -3305, not a guessed key. */
    if(BLOCK_WORD(PREFIX_POLICY)!=0xfffff317u && sector<=255u){
        do{
            if(!--count)return 0;
            ++sector;
        }while(sector<=255u);
        /* Original quirk: skipping protected sectors does not advance input. */
    }
    if(!BLOCK_WORD(LOCK_BYPASS))(void)native_ros_twai_sem(2,-1);
    unsigned geometry=BLOCK_WORD(BLOCK_SECTORS);
    unsigned offset=sector&(geometry-1u);
    if(offset){
        unsigned part=geometry-offset;
        if(count<part)part=count;
        if(write_fixed_range(sector,sector+part-1u,input)){
            release_if_required();return -1;
        }
        input+=part*512u;count-=part;sector+=part;
        if(!count){release_if_required();return 0;}
    }
    unsigned blocks=count,shift=BLOCK_BYTE(BLOCK_SHIFT)&31u;
    while(shift>8u){blocks>>=8;shift-=8u;}
    blocks>>=shift;
    /* The native loop uses signed JRLT on these word values. */
    for(unsigned index=0;(int)index<(int)blocks;++index){
        if(write_current_block(sector,input)){
            release_if_required();return -1;
        }
        geometry=BLOCK_WORD(BLOCK_SECTORS);
        input+=geometry*512u;count-=geometry;sector+=geometry;
        if(!count){release_if_required();return 0;}
    }
    int status=write_fixed_range(sector,sector+count-1u,input);
    release_if_required();
    return status;
}

/* Ordinary C support only; no new factory entry or CPU wrapper. */
__attribute__((used,noinline))
unsigned native_usb_BlockReadCAdapter(unsigned d,unsigned s,unsigned n,unsigned p)
{return (unsigned)native_fs_block_read(d,s,n,p);}
__attribute__((used,noinline))
unsigned native_usb_BlockWriteCAdapter(unsigned d,unsigned s,unsigned n,unsigned p)
{return (unsigned)native_fs_block_write(d,s,n,p);}
