/* SPDX-License-Identifier: Apache-2.0
 * Complete original block-loop policies, including retry and prefix quirks.
 * Re-read the active NAND geometry on each retry and each completed block. */
#include "native_fs_physical_state.h"
#include "native_fs_block_dispatch.h"
#include "usb_transport_abi.h"

static void release_if_required(void)
{
    /* The original reloads this word on exit; do not cache lock ownership. */
    if(!native_usb_storage_busy)(void)native_ros_sig_sem(ROS_SEM_BLOCK_IO);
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
        unsigned last=first+FS_SLOT(geometry).sectors_per_block-1u;
        if(native_fs_WritePhysicalRange(first,last,input)==0)return 0;
    }
    return -1;
}

BLOCK_FN(native_fs_block_read)
int native_fs_block_read(unsigned drive,unsigned sector,unsigned count,ft_u32 output)
{
    (void)drive; /* R6 is overwritten; this entry has no drive dispatch. */
    if(!count)return 0;
    if(!native_usb_storage_busy)(void)native_ros_twai_sem(ROS_SEM_BLOCK_IO,ROS_SEM_WAIT_FOREVER);
    int status=0;
    do{
        /* Failure is exactly -1; later sectors are still attempted. */
        if(native_fs_ReadPhysicalSector(sector,output)==-1)status=-1;
        output+=FS_SECTOR_BYTES;++sector;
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
    if(FS_SLOT(prefix_policy)!=0xfffff317u && sector<FS_PREFIX_SECTORS){
        do{
            if(!--count)return 0;
            ++sector;
        }while(sector<FS_PREFIX_SECTORS);
        /* Original quirk: skipping protected sectors does not advance input. */
    }
    if(!FS_SLOT(storage_busy))(void)native_ros_twai_sem(ROS_SEM_BLOCK_IO,ROS_SEM_WAIT_FOREVER);
    unsigned geometry=FS_SLOT(geometry).sectors_per_block;
    unsigned offset=sector&(geometry-1u);
    if(offset){
        unsigned part=geometry-offset;
        if(count<part)part=count;
        if(write_fixed_range(sector,sector+part-1u,input)){
            release_if_required();return -1;
        }
        input+=part*FS_SECTOR_BYTES;count-=part;sector+=part;
        if(!count){release_if_required();return 0;}
    }
    unsigned blocks=count,shift=FS_SLOT(geometry).sector_shift_low&31u;
    while(shift>8u){blocks>>=8;shift-=8u;}
    blocks>>=shift;
    /* The native loop uses signed JRLT on these word values. */
    for(unsigned index=0;(int)index<(int)blocks;++index){
        if(write_current_block(sector,input)){
            release_if_required();return -1;
        }
        geometry=FS_SLOT(geometry).sectors_per_block;
        input+=geometry*FS_SECTOR_BYTES;count-=geometry;sector+=geometry;
        if(!count){release_if_required();return 0;}
    }
    int status=write_fixed_range(sector,sector+count-1u,input);
    release_if_required();
    return status;
}

/* Preserve the original status bits across the unsigned USB interface. */
__attribute__((used,noinline))
unsigned native_usb_BlockReadCAdapter(unsigned d,unsigned s,unsigned n,unsigned p)
{return (unsigned)native_fs_block_read(d,s,n,p);}
__attribute__((used,noinline))
unsigned native_usb_BlockWriteCAdapter(unsigned d,unsigned s,unsigned n,unsigned p)
{return (unsigned)native_fs_block_write(d,s,n,p);}
