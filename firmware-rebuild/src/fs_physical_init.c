/* SPDX-License-Identifier: Apache-2.0 */
/* Full original Init294: MMIO order, timeout, descriptor selection, ten typed
 * callback producers and original allocation/failure ownership preserved. */
#include "native_fs_bus_registers.h"
#include "native_fs_physical_state.h"
#include "native_fs_block_maps.h"
#include "native_fs_physical_init.h"
#include "physical_init_cpu.h"
#define INIT_FN(n) __attribute__((noinline,used,section(".c_" #n)))

INIT_FN(native_fs_InitializePhysicalMedia)
int native_fs_InitializePhysicalMedia(void)
{
    FS_SLOT(prefix_policy)=1;
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.function),3);physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.setup),4);
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.direction),4);
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.function),2);physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.setup),5);
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_ADDRESS);physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.direction),5);
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.function),1);physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.setup),6);
    physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_READY);physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.direction),6);
    FS_NAND_ROUTE=(unsigned char)(FS_NAND_ROUTE&0xfcu);
    physical_atomic_set(FS_REG_ADDR(FS_NAND_ROUTE),0);
    FS_NAND_ROUTE=(unsigned char)(FS_NAND_ROUTE&0xf3u);
    physical_atomic_set(FS_REG_ADDR(FS_NAND_ROUTE),2);
    FS_NAND_ECC.control=0;FS_NAND_TIMING=0x42;
    FS_NAND_BANK=(unsigned char)(FS_NAND_BANK&0xf3u);
    physical_atomic_set(FS_REG_ADDR(FS_NAND_BANK),2);
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_SELECT),1);physical_atomic_set(FS_REG_ADDR(FS_NAND_SELECT_SETUP),1);
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.function),0);physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.setup),7);
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_WRITE);physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.direction),7);
    FS_NAND_ECC.setup=(unsigned char)(FS_NAND_ECC.setup&0xfcu);
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_SELECT),1);physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_ADDRESS);
    physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);FS_NAND_IO=0xff;
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);
    if(!(FS_NAND_PORT.lines&FS_NAND_READY_MASK)){
        unsigned count=1;
        while(count<=0x8c9fu){
            unsigned ready=FS_NAND_PORT.lines&FS_NAND_READY_MASK;
            ++count; /* Original conditional delay always increments. */
            if(ready){count=0;break;}
        }
        if(count){physical_atomic_set(FS_REG_ADDR(FS_NAND_SELECT),1);return -1;}
    }
    physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);FS_NAND_IO=0x90;
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_ADDRESS);
    FS_NAND_IO=0;physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_ADDRESS);
    physical_read_id_settle();
    unsigned manufacturer=FS_NAND_IO;
    unsigned device=FS_NAND_IO;
    (void)FS_NAND_IO;(void)FS_NAND_IO;
    physical_atomic_set(FS_REG_ADDR(FS_NAND_SELECT),1);
    unsigned index=0;
    while(index<9u && native_fs_nand_geometries[index].device_id!=device)++index;
    if(index==9u)return -1;
    native_fs_nand_geometry const *g=&native_fs_nand_geometries[index];
    FS_SLOT(geometry).family=g->family;FS_SLOT(geometry).sectors_per_block=g->sectors_per_block;
    FS_SLOT(geometry).sector_shift=g->sector_shift;FS_SLOT(geometry).usable_blocks=g->usable_blocks;
    FS_SLOT(geometry).plane_mask=g->geometry_word20;
    unsigned copyback=0;
    if(manufacturer==0xecu || manufacturer==0xadu || manufacturer==0x20u)copyback=g->copyback_capable;
    unsigned family=FS_SLOT(geometry).family!=0;
    native_fs_nand_operations const *ops=&native_fs_nand_operation_families[family];
    /* Original stores CheckBlank after ProgramSpare; keep that producer order. */
    FS_SLOT(ops).noop0=ops->noop0;FS_SLOT(ops).noop1=ops->noop1;FS_SLOT(ops).check_bad=ops->check_bad;
    FS_SLOT(ops).erase_block=ops->erase_block;FS_SLOT(ops).read_data=ops->read_data;
    FS_SLOT(ops).program_data=ops->program_data;FS_SLOT(ops).read_spare=ops->read_spare;
    FS_SLOT(ops).program_spare=ops->program_spare;FS_SLOT(ops).check_blank=ops->check_blank;
    FS_SLOT(ops).copy_back=copyback?ops->copy_back:0;
    FS_SLOT(geometry).first_block=family?40u:320u;
    FS_SLOT(geometry).block_limit=FS_SLOT(geometry).usable_blocks+(family?40u:320u);
    unsigned start=FS_SLOT(geometry).first_block;
    unsigned blocks=FS_SLOT(geometry).usable_blocks;
    FS_SLOT(geometry).last_block=start+blocks-1u;
    if(!FS_STORAGE_VIEW.scratch){
        FS_STORAGE_VIEW.scratch=native_runtime_malloc(FS_SLOT(geometry).family?0x20000u:0x4000u);
        if(!FS_STORAGE_VIEW.scratch)return -1;
    }
    if(!FS_STORAGE_VIEW.logical_map){
        FS_STORAGE_VIEW.logical_map=native_runtime_malloc(FS_SLOT(geometry).block_limit<<1);
        if(!FS_STORAGE_VIEW.logical_map){
            native_runtime_free(FS_STORAGE_VIEW.scratch);FS_STORAGE_VIEW.scratch=0;return -1;
        }
    }
    if(!FS_STORAGE_VIEW.physical_map){
        FS_STORAGE_VIEW.physical_map=native_runtime_malloc(FS_SLOT(geometry).block_limit<<1);
        if(!FS_STORAGE_VIEW.physical_map){
            native_runtime_free(FS_STORAGE_VIEW.scratch);FS_STORAGE_VIEW.scratch=0;
            native_runtime_free(FS_STORAGE_VIEW.logical_map);FS_STORAGE_VIEW.logical_map=0;return -1;
        }
    }
    FS_SLOT(storage_busy)=0;FS_SLOT(family0_program)=0;
    int result=native_fs_ScanPhysicalMap();
    if(result==-1){
        native_runtime_free(FS_STORAGE_VIEW.physical_map);FS_STORAGE_VIEW.physical_map=0;
        native_runtime_free(FS_STORAGE_VIEW.scratch);FS_STORAGE_VIEW.scratch=0;
        native_runtime_free(FS_STORAGE_VIEW.logical_map);FS_STORAGE_VIEW.logical_map=0;
    }
    return result;
}

/* Original storage belongs to the dynamic media initializer. */
__attribute__((used,aligned(4),section(".bss.native_fs_LiveOperations")))
__typeof__(native_fs_LiveOperations) native_fs_LiveOperations;
_Static_assert(sizeof(native_fs_LiveOperations)==40,"native_fs_LiveOperations extent");
__attribute__((used,aligned(4),section(".bss.native_fs_ActiveGeometry")))
__typeof__(native_fs_ActiveGeometry) native_fs_ActiveGeometry;
_Static_assert(sizeof(native_fs_ActiveGeometry)==32,"native_fs_ActiveGeometry extent");
__attribute__((used,aligned(2),section(".bss.native_fs_NextBlockCursor")))
__typeof__(native_fs_NextBlockCursor) native_fs_NextBlockCursor;
_Static_assert(sizeof(native_fs_NextBlockCursor)==2,"native_fs_NextBlockCursor extent");
__attribute__((used,aligned(4),section(".bss.native_fs_Family0ProgramFlag")))
__typeof__(native_fs_Family0ProgramFlag) native_fs_Family0ProgramFlag;
_Static_assert(sizeof(native_fs_Family0ProgramFlag)==4,"native_fs_Family0ProgramFlag extent");
