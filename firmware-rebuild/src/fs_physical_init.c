/* SPDX-License-Identifier: Apache-2.0 */
/* Full original Init294: MMIO order, timeout, descriptor selection, ten typed
 * callback producers and original allocation/failure ownership preserved. */
#include "native_fs_physical_init.h"
#include "physical_init_cpu.h"
#define INIT_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define IW(a) (*(volatile unsigned *)(a))
#define IB(a) (*(volatile unsigned char *)(a))
#define IOPS (*(volatile native_fs_nand_operations *)0x2308b90u)

INIT_FN(native_fs_InitializePhysicalMedia)
int native_fs_InitializePhysicalMedia(void)
{
    IW(0x2308be8u)=1;
    physical_atomic_clear(0x402dbu,3);physical_atomic_clear(0x402d8u,4);
    physical_atomic_clear(0x402d9u,4);physical_atomic_set(0x402dau,4);
    physical_atomic_clear(0x402dbu,2);physical_atomic_clear(0x402d8u,5);
    physical_atomic_clear(0x402d9u,5);physical_atomic_set(0x402dau,5);
    physical_atomic_clear(0x402dbu,1);physical_atomic_clear(0x402d8u,6);
    physical_atomic_set(0x402d9u,6);physical_atomic_clear(0x402dau,6);
    IB(0x300047u)=(unsigned char)(IB(0x300047u)&0xfcu);
    physical_atomic_set(0x300047u,0);
    IB(0x300047u)=(unsigned char)(IB(0x300047u)&0xf3u);
    physical_atomic_set(0x300047u,2);
    IB(0x300103u)=0;IB(0x48120u)=0x42;
    IB(0x30004au)=(unsigned char)(IB(0x30004au)&0xf3u);
    physical_atomic_set(0x30004au,2);
    physical_atomic_clear(0x300022u,1);physical_atomic_set(0x300023u,1);
    physical_atomic_clear(0x402dbu,0);physical_atomic_clear(0x402d8u,7);
    physical_atomic_clear(0x402d9u,7);physical_atomic_set(0x402dau,7);
    IB(0x300100u)=(unsigned char)(IB(0x300100u)&0xfcu);
    physical_atomic_clear(0x300022u,1);physical_atomic_clear(0x402d9u,5);
    physical_atomic_set(0x402d9u,4);IB(0x4000000u)=0xff;
    physical_atomic_clear(0x402d9u,4);
    if(!(IB(0x402d9u)&0x40u)){
        unsigned count=1;
        while(count<=0x8c9fu){
            unsigned ready=IB(0x402d9u)&0x40u;
            ++count; /* Original conditional delay always increments. */
            if(ready){count=0;break;}
        }
        if(count){physical_atomic_set(0x300022u,1);return -1;}
    }
    physical_atomic_set(0x402d9u,4);IB(0x4000000u)=0x90;
    physical_atomic_clear(0x402d9u,4);physical_atomic_set(0x402d9u,5);
    IB(0x4000000u)=0;physical_atomic_clear(0x402d9u,5);
    physical_read_id_settle();
    unsigned manufacturer=IB(0x4000000u);
    unsigned device=IB(0x4000000u);
    (void)IB(0x4000000u);(void)IB(0x4000000u);
    physical_atomic_set(0x300022u,1);
    unsigned index=0;
    while(index<9u && native_fs_nand_geometries[index].device_id!=device)++index;
    if(index==9u)return -1;
    native_fs_nand_geometry const *g=&native_fs_nand_geometries[index];
    IW(0x2308bb8u)=g->family;IW(0x2308bbcu)=g->sectors_per_block;
    IW(0x2308bc0u)=g->sector_shift;IW(0x2308bc4u)=g->usable_blocks;
    IW(0x2308bd4u)=g->geometry_word20;
    unsigned copyback=0;
    if(manufacturer==0xecu || manufacturer==0xadu || manufacturer==0x20u)copyback=g->copyback_capable;
    unsigned family=IW(0x2308bb8u)!=0;
    native_fs_nand_operations const *ops=&native_fs_nand_operation_families[family];
    /* Original stores CheckBlank after ProgramSpare; keep that producer order. */
    IOPS.noop0=ops->noop0;IOPS.noop1=ops->noop1;IOPS.check_bad=ops->check_bad;
    IOPS.erase_block=ops->erase_block;IOPS.read_data=ops->read_data;
    IOPS.program_data=ops->program_data;IOPS.read_spare=ops->read_spare;
    IOPS.program_spare=ops->program_spare;IOPS.check_blank=ops->check_blank;
    IOPS.copy_back=copyback?ops->copy_back:0;
    IW(0x2308bccu)=family?40u:320u;
    IW(0x2308bc8u)=IW(0x2308bc4u)+(family?40u:320u);
    unsigned start=IW(0x2308bccu);
    unsigned blocks=IW(0x2308bc4u);
    IW(0x2308bd0u)=start+blocks-1u;
    if(!IW(0x23918d4u)){
        IW(0x23918d4u)=native_runtime_malloc(IW(0x2308bb8u)?0x20000u:0x4000u);
        if(!IW(0x23918d4u))return -1;
    }
    if(!IW(0x23918ccu)){
        IW(0x23918ccu)=native_runtime_malloc(IW(0x2308bc8u)<<1);
        if(!IW(0x23918ccu)){
            native_runtime_free(IW(0x23918d4u));IW(0x23918d4u)=0;return -1;
        }
    }
    if(!IW(0x23918d0u)){
        IW(0x23918d0u)=native_runtime_malloc(IW(0x2308bc8u)<<1);
        if(!IW(0x23918d0u)){
            native_runtime_free(IW(0x23918d4u));IW(0x23918d4u)=0;
            native_runtime_free(IW(0x23918ccu));IW(0x23918ccu)=0;return -1;
        }
    }
    IW(0x2308be0u)=0;IW(0x2308be4u)=0;
    int result=native_fs_ScanPhysicalMap();
    if(result==-1){
        native_runtime_free(IW(0x23918d0u));IW(0x23918d0u)=0;
        native_runtime_free(IW(0x23918d4u));IW(0x23918d4u)=0;
        native_runtime_free(IW(0x23918ccu));IW(0x23918ccu)=0;
    }
    return result;
}
