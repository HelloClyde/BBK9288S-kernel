/* Full two-family read-only protocol bodies. All command/address bytes, DMA,
 * polls and cleanup are ordinary C; only CPU/atomic bit bridges use ASM. */
#include "native_fs_physical_read.h"
#include "physical_read_cpu.h"
#define NANDREAD_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define NW(a) (*(volatile unsigned *)(a))
#define NH(a) (*(volatile unsigned short *)(a))
#define NB(a) (*(volatile unsigned char *)(a))

static __attribute__((always_inline)) inline int wait_ready(unsigned raw_limit)
{
    unsigned remaining=raw_limit-1u;
    while(remaining){
        unsigned ready=NB(0x402d9u)&0x40u;
        --remaining; /* Original conditional branch delay slot always runs. */
        if(ready){++remaining;break;}
    }
    return remaining?0:-1;
}
NANDREAD_FN(native_fs_Nand0WaitReady)
int native_fs_Nand0WaitReady(unsigned raw_limit){return wait_ready(raw_limit);}
NANDREAD_FN(native_fs_Nand1WaitReady)
int native_fs_Nand1WaitReady(unsigned raw_limit){return wait_ready(raw_limit);}

static __attribute__((always_inline)) inline void begin_read(void)
{
    physical_atomic_clear(0x300022u,1);
    physical_atomic_set(0x402d9u,4);
}
static __attribute__((always_inline)) inline void begin_addresses(void)
{
    physical_atomic_clear(0x402d9u,4);
    physical_atomic_set(0x402d9u,5);
}
static __attribute__((always_inline)) inline void confirm_family1(void)
{
    physical_atomic_clear(0x402d9u,5);
    physical_atomic_set(0x402d9u,4);
    NB(0x4000000u)=0x30;
    physical_atomic_clear(0x402d9u,4);
}
static __attribute__((always_inline)) inline int read_dma(unsigned char *output)
{
    physical_atomic_set(0x300101u,0);
    physical_atomic_set(0x300102u,0);
    unsigned saved_psr=physical_save_clear_psr();
    NW(0x48240u)=0;
    NH(0x48240u)=512;
    NB(0x48243u)=128;
    NW(0x48244u)=0x4000000u;
    unsigned input_flags=NB(0x48247u)&15u;
    NB(0x48247u)=(unsigned char)input_flags;
    NW(0x48248u)=(unsigned)output;
    physical_atomic_clear(0x4824bu,7);
    unsigned mode=NB(0x4824bu)|0x70u;
    NB(0x4824bu)=(unsigned char)mode;
    physical_atomic_set(0x4824cu,0);
    physical_atomic_set(0x4029au,2);
    unsigned remaining=59;
    while(remaining){
        unsigned busy=NB(0x4824cu)&1u;
        --remaining;
        if(!busy){++remaining;break;}
    }
    physical_restore_psr(saved_psr);
    physical_atomic_clear(0x300102u,0);
    physical_atomic_set(0x300022u,1);
    if(remaining==0)return -1;
    unsigned count=0x752fu;
    do{
        unsigned ready=NB(0x300101u)&1u;
        --count; /* Original JRNE.D decrements even when it exits successfully. */
        if(ready)return 0;
    }while(count);
    return -1;
}

NANDREAD_FN(native_fs_Nand0ReadData)
int native_fs_Nand0ReadData(unsigned sector,unsigned char *output)
{
    begin_read();
    NB(0x4000000u)=0;
    begin_addresses();
    NB(0x4000000u)=0;
    NB(0x4000000u)=(unsigned char)sector;
    NB(0x4000000u)=(unsigned char)(sector>>8);
    NB(0x4000000u)=(unsigned char)(sector>>16);
    physical_atomic_clear(0x402d9u,5);
    if(native_fs_Nand0WaitReady(600)==-1){physical_atomic_set(0x300022u,1);return -1;}
    return read_dma(output);
}
NANDREAD_FN(native_fs_Nand1ReadData)
int native_fs_Nand1ReadData(unsigned sector,unsigned char *output)
{
    begin_read();
    NB(0x4000000u)=0;
    begin_addresses();
    NB(0x4000000u)=0;
    NB(0x4000000u)=(unsigned char)((sector&3u)<<1);
    NB(0x4000000u)=(unsigned char)(sector>>2);
    NB(0x4000000u)=(unsigned char)(sector>>10);
    NB(0x4000000u)=(unsigned char)(sector>>18);
    confirm_family1();
    if(native_fs_Nand1WaitReady(600)==-1){physical_atomic_set(0x300022u,1);return -1;}
    return read_dma(output);
}
NANDREAD_FN(native_fs_Nand0ReadSpare)
int native_fs_Nand0ReadSpare(unsigned sector,unsigned char *output)
{
    begin_read();
    NB(0x4000000u)=0x50;
    begin_addresses();
    NB(0x4000000u)=0;
    NB(0x4000000u)=(unsigned char)sector;
    NB(0x4000000u)=(unsigned char)(sector>>8);
    NB(0x4000000u)=(unsigned char)(sector>>16);
    physical_atomic_clear(0x402d9u,5);
    if(native_fs_Nand0WaitReady(600)==-1){physical_atomic_set(0x300022u,1);return -1;}
    unsigned address=(unsigned)output;
    for(unsigned count=16;count;--count){unsigned byte=NB(0x4000000u);NB(address)=(unsigned char)byte;++address;}
    physical_atomic_set(0x300022u,1);
    return 0;
}
NANDREAD_FN(native_fs_Nand1ReadSpare)
int native_fs_Nand1ReadSpare(unsigned sector,unsigned char *output)
{
    begin_read();
    NB(0x4000000u)=0;
    begin_addresses();
    NB(0x4000000u)=(unsigned char)((sector&3u)<<4);
    NB(0x4000000u)=8;
    NB(0x4000000u)=(unsigned char)(sector>>2);
    NB(0x4000000u)=(unsigned char)(sector>>10);
    NB(0x4000000u)=(unsigned char)(sector>>18);
    confirm_family1();
    if(native_fs_Nand1WaitReady(600)==-1){physical_atomic_set(0x300022u,1);return -1;}
    unsigned address=(unsigned)output;
    for(unsigned count=16;count;--count){unsigned byte=NB(0x4000000u);NB(address)=(unsigned char)byte;++address;}
    physical_atomic_set(0x300022u,1);
    return 0;
}
