/* Full original program/erase/copyback algorithms. Static draft only: no
 * hardware, timing, FTL session, live slots or whole-image validation claimed. */
#include "native_fs_nand_protocol.h"
#include "physical_read_cpu.h"
#define NAND_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define NW(a) (*(volatile unsigned *)(a))
#define NH(a) (*(volatile unsigned short *)(a))
#define NB(a) (*(volatile unsigned char *)(a))

static __attribute__((always_inline)) inline void finish_write(void)
{physical_atomic_set(0x300022u,1);physical_atomic_clear(0x402d9u,7);}
static __attribute__((always_inline)) inline void begin_write(void)
{physical_atomic_set(0x402d9u,7);physical_atomic_clear(0x300022u,1);physical_atomic_set(0x402d9u,4);}
static __attribute__((always_inline)) inline void begin_addresses(void)
{physical_atomic_clear(0x402d9u,4);physical_atomic_set(0x402d9u,5);}
static __attribute__((always_inline)) inline void program_confirm(void)
{
    physical_atomic_set(0x402d9u,4);NB(0x4000000u)=0x10;
    physical_atomic_clear(0x402d9u,4);
}
static __attribute__((always_inline)) inline int program_dma(const unsigned char *input)
{
    physical_atomic_set(0x300101u,0);
    physical_atomic_set(0x300102u,0);
    unsigned saved_psr=physical_save_clear_psr();
    NW(0x48240u)=0;
    NH(0x48240u)=512;
    NB(0x48243u)=0x80;
    NW(0x48244u)=(unsigned)input;
    unsigned mode=NB(0x48247u)&0x3fu;
    NB(0x48247u)=(unsigned char)mode;
    mode=NB(0x48247u)|0x30u; /* Required second actual MMIO read. */
    NB(0x48247u)=(unsigned char)mode;
    NW(0x48248u)=0x4000000u;
    mode=NB(0x4824bu)&0x0fu;
    NB(0x4824bu)=(unsigned char)mode;
    physical_atomic_set(0x4824bu,6);
    physical_atomic_set(0x4824cu,0);
    physical_atomic_set(0x4029au,2);
    unsigned remaining=59;
    while(remaining){
        unsigned busy=NB(0x4824cu)&1u;
        --remaining; /* JRNE.D always consumes its decrement slot. */
        if(!busy){++remaining;break;}
    }
    physical_restore_psr(saved_psr);
    physical_atomic_clear(0x300102u,0);
    return remaining?0:-1;
}
static __attribute__((always_inline)) inline int wait_program_ecc(void)
{
    unsigned remaining=0x752fu;
    do{
        unsigned ready=NB(0x300101u)&1u;
        --remaining; /* Also decremented by the successful original JRNE.D. */
        if(ready)return 0;
    }while(remaining);
    return -1;
}

NAND_FN(native_fs_Nand0ProgramData)
int native_fs_Nand0ProgramData(unsigned sector,const unsigned char *input)
{
    unsigned block=sector>>5;
    if(block<=0x13fu)return -1;
    if(block>=NW(0x2308bc8u))return -1;
    begin_write();
    NB(0x4000000u)=0;
    NB(0x4000000u)=0x80;
    begin_addresses();
    NB(0x4000000u)=0;
    NB(0x4000000u)=(unsigned char)sector;
    NB(0x4000000u)=(unsigned char)(sector>>8);
    NB(0x4000000u)=(unsigned char)(sector>>16);
    physical_atomic_clear(0x402d9u,5);
    if(program_dma(input)==-1){finish_write();return -1;}
    program_confirm();
    if(native_fs_Nand0WaitReady(0x1d4c0u)==-1){finish_write();return -1;}
    unsigned char status;
    if(native_fs_Nand0ReadStatus(&status)==-1){finish_write();return -1;}
    finish_write();
    if(status&1u)return -1;
    return wait_program_ecc();
}
NAND_FN(native_fs_Nand1ProgramData)
int native_fs_Nand1ProgramData(unsigned sector,const unsigned char *input)
{
    unsigned block=sector>>8;
    if(block<=0x27u)return -1;
    if(block>=NW(0x2308bc8u))return -1;
    begin_write();
    NB(0x4000000u)=0x80;
    begin_addresses();
    NB(0x4000000u)=0;
    NB(0x4000000u)=(unsigned char)((sector&3u)<<1);
    NB(0x4000000u)=(unsigned char)(sector>>2);
    NB(0x4000000u)=(unsigned char)(sector>>10);
    NB(0x4000000u)=(unsigned char)(sector>>18);
    physical_atomic_clear(0x402d9u,5);
    if(program_dma(input)==-1){finish_write();return -1;}
    program_confirm();
    if(native_fs_Nand1WaitReady(0x1d4c0u)==-1){finish_write();return -1;}
    unsigned char status;
    if(native_fs_Nand1ReadStatus(&status)==-1){finish_write();return -1;}
    finish_write();
    if(status&1u)return -1;
    return wait_program_ecc();
}
NAND_FN(native_fs_Nand0ProgramSpare)
int native_fs_Nand0ProgramSpare(unsigned sector,const unsigned char *input)
{
    unsigned block=sector>>5;
    if(block<=0x13fu)return -1;
    if(block>=NW(0x2308bc8u))return -1;
    begin_write();
    NB(0x4000000u)=0x50;
    NB(0x4000000u)=0x80;
    begin_addresses();
    NB(0x4000000u)=0;
    NB(0x4000000u)=(unsigned char)sector;
    NB(0x4000000u)=(unsigned char)(sector>>8);
    NB(0x4000000u)=(unsigned char)(sector>>16);
    physical_atomic_clear(0x402d9u,5);
    for(unsigned i=0;i<16;++i){unsigned byte=input[i];NB(0x4000000u)=(unsigned char)byte;}
    program_confirm();
    if(native_fs_Nand0WaitReady(0x1d4c0u)==-1){finish_write();return -1;}
    unsigned char status;
    if(native_fs_Nand0ReadStatus(&status)==-1){finish_write();return -1;}
    finish_write();
    return(status&1u)?-1:0;
}
NAND_FN(native_fs_Nand1ProgramSpare)
int native_fs_Nand1ProgramSpare(unsigned sector,const unsigned char *input)
{
    unsigned block=sector>>8;
    if(block<=0x27u)return -1;
    if(block>=NW(0x2308bc8u))return -1;
    begin_write();
    NB(0x4000000u)=0x80;
    begin_addresses();
    NB(0x4000000u)=(unsigned char)((sector&3u)<<4);
    NB(0x4000000u)=8;
    NB(0x4000000u)=(unsigned char)(sector>>2);
    NB(0x4000000u)=(unsigned char)(sector>>10);
    NB(0x4000000u)=(unsigned char)(sector>>18);
    physical_atomic_clear(0x402d9u,5);
    for(unsigned i=0;i<16;++i){unsigned byte=input[i];NB(0x4000000u)=(unsigned char)byte;}
    program_confirm();
    if(native_fs_Nand1WaitReady(0x1d4c0u)==-1){finish_write();return -1;}
    unsigned char status;
    if(native_fs_Nand1ReadStatus(&status)==-1){finish_write();return -1;}
    finish_write();
    return(status&1u)?-1:0;
}

NAND_FN(native_fs_Nand0EraseBlock)
int native_fs_Nand0EraseBlock(unsigned block)
{
    if(block<=0x13fu)return -1;
    if(block>=NW(0x2308bc8u))return -1;
    if(native_fs_Nand0CheckBad(block)==-1)return -1;
    unsigned row=block<<5;
    begin_write();
    NB(0x4000000u)=0x60;
    begin_addresses();
    NB(0x4000000u)=(unsigned char)row;
    NB(0x4000000u)=(unsigned char)(row>>8);
    NB(0x4000000u)=(unsigned char)(row>>16);
    physical_atomic_clear(0x402d9u,5);
    physical_atomic_set(0x402d9u,4);
    NB(0x4000000u)=0xd0;
    physical_atomic_clear(0x402d9u,4);
    if(native_fs_Nand0WaitReady(0x249f0du)==-1){finish_write();return -1;}
    unsigned char status;
    if(native_fs_Nand0ReadStatus(&status)==-1){finish_write();return -1;}
    finish_write();
    if(status&1u)return -1;
    NW(0x2308be4u)=1; /* Family0 only: original store2082238. */
    return 0;
}
NAND_FN(native_fs_Nand1EraseBlock)
int native_fs_Nand1EraseBlock(unsigned block)
{
    if(block<=0x27u)return -1;
    if(block>=NW(0x2308bc8u))return -1;
    if(native_fs_Nand1CheckBad(block)==-1)return -1;
    begin_write();
    NB(0x4000000u)=0x60;
    begin_addresses();
    NB(0x4000000u)=(unsigned char)(block<<6);
    NB(0x4000000u)=(unsigned char)(block>>2);
    NB(0x4000000u)=(unsigned char)(block>>10);
    physical_atomic_clear(0x402d9u,5);
    physical_atomic_set(0x402d9u,4);
    NB(0x4000000u)=0xd0;
    physical_atomic_clear(0x402d9u,4);
    if(native_fs_Nand1WaitReady(0x249f0du)==-1){finish_write();return -1;}
    unsigned char status;
    if(native_fs_Nand1ReadStatus(&status)==-1){finish_write();return -1;}
    finish_write();
    return(status&1u)?-1:0; /* No family0 modification-word store here. */
}

NAND_FN(native_fs_Nand0CopyBack)
int native_fs_Nand0CopyBack(unsigned destination_sector,unsigned source_sector,unsigned count)
{
    if((destination_sector>>5)<=0x13fu)return -1;
    if(count==0)return 0; /* Original R4 was reloaded with count before JP. */
    physical_atomic_set(0x402d9u,7);
    physical_atomic_clear(0x300022u,1);
    do{
        physical_atomic_set(0x402d9u,4);
        NB(0x4000000u)=0;
        begin_addresses();
        NB(0x4000000u)=0;
        NB(0x4000000u)=(unsigned char)source_sector;
        NB(0x4000000u)=(unsigned char)(source_sector>>8);
        NB(0x4000000u)=(unsigned char)(source_sector>>16);
        physical_atomic_clear(0x402d9u,5);
        if(native_fs_Nand0WaitReady(600)==-1){finish_write();return -1;}
        physical_atomic_set(0x402d9u,4);
        NB(0x4000000u)=0x8a;
        begin_addresses();
        NB(0x4000000u)=0;
        NB(0x4000000u)=(unsigned char)destination_sector;
        NB(0x4000000u)=(unsigned char)(destination_sector>>8);
        NB(0x4000000u)=(unsigned char)(destination_sector>>16);
        physical_atomic_clear(0x402d9u,5);
        program_confirm();
        if(native_fs_Nand0WaitReady(0x1d4c0u)==-1){finish_write();return -1;}
        unsigned char status;
        if(native_fs_Nand0ReadStatus(&status)==-1){finish_write();return -1;}
        if(status&1u){finish_write();return -1;}
        ++source_sector;
        --count;
        ++destination_sector; /* Branch delay executes on final iteration too. */
    }while(count);
    finish_write();
    return 0;
}
NAND_FN(native_fs_Nand1CopyBack)
int native_fs_Nand1CopyBack(unsigned destination_sector,unsigned source_sector,unsigned count)
{
    unsigned source_page=source_sector>>2;
    unsigned destination_page=destination_sector>>2;
    physical_atomic_set(0x402d9u,7);
    physical_atomic_clear(0x300022u,1);
    unsigned pages=count>>2; /* Original truncates; no added bounds/alignment. */
    while(pages){
        physical_atomic_set(0x402d9u,4);
        NB(0x4000000u)=0;
        begin_addresses();
        NB(0x4000000u)=0;
        NB(0x4000000u)=0;
        NB(0x4000000u)=(unsigned char)source_page;
        NB(0x4000000u)=(unsigned char)(source_page>>8);
        NB(0x4000000u)=(unsigned char)(source_page>>16);
        physical_atomic_clear(0x402d9u,5);
        physical_atomic_set(0x402d9u,4);
        NB(0x4000000u)=0x35;
        physical_atomic_clear(0x402d9u,4);
        int result=native_fs_Nand1WaitReady(600);
        if(result==-1){finish_write();return result;}
        physical_atomic_set(0x402d9u,4);
        NB(0x4000000u)=0x85;
        begin_addresses();
        NB(0x4000000u)=0;
        NB(0x4000000u)=0;
        NB(0x4000000u)=(unsigned char)destination_page;
        NB(0x4000000u)=(unsigned char)(destination_page>>8);
        NB(0x4000000u)=(unsigned char)(destination_page>>16);
        physical_atomic_clear(0x402d9u,5);
        program_confirm();
        result=native_fs_Nand1WaitReady(0x1d4c0u);
        if(result==-1){finish_write();return result;}
        unsigned char status;
        result=native_fs_Nand1ReadStatus(&status);
        if(result==-1){finish_write();return result;}
        /* Original ignores status bit0 in this family. Do not invent a check. */
        ++destination_page;
        --pages;
        ++source_page;
    }
    finish_write();
    return 0;
}
