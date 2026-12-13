/* Complete original two-family status, marker/blank tests and true no-ops.
 * Commands, addresses, FIFO consumption and loops are ordinary C. */
#include "native_fs_nand_protocol.h"
#include "physical_read_cpu.h"
#define NAND_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define NB(a) (*(volatile unsigned char *)(a))

NAND_FN(native_fs_Nand0Noop0)
int native_fs_Nand0Noop0(void){return 1;} /* 2082110: word6C14 LD R4,1; RET. */
NAND_FN(native_fs_Nand0Noop1)
int native_fs_Nand0Noop1(void){return 0;} /* 2082114: distinct real slot. */
NAND_FN(native_fs_Nand1Noop0)
int native_fs_Nand1Noop0(void){return 1;} /* 20827D0: word6C14 LD R4,1; RET. */
NAND_FN(native_fs_Nand1Noop1)
int native_fs_Nand1Noop1(void){return 0;} /* 20827D4: distinct real slot. */

static __attribute__((always_inline)) inline int read_status(unsigned char *output)
{
    if((NB(0x402d9u)&0x40u)==0)return -1; /* No output producer on this path. */
    physical_atomic_set(0x402d9u,4);
    NB(0x4000000u)=0x70;
    physical_atomic_clear(0x402d9u,4);
    unsigned status=NB(0x4000000u);
    *output=(unsigned char)status;
    return 0;
}
NAND_FN(native_fs_Nand0ReadStatus)
int native_fs_Nand0ReadStatus(unsigned char *status_output){return read_status(status_output);}
NAND_FN(native_fs_Nand1ReadStatus)
int native_fs_Nand1ReadStatus(unsigned char *status_output){return read_status(status_output);}

NAND_FN(native_fs_Nand0CheckBlank)
int native_fs_Nand0CheckBlank(unsigned block)
{
    unsigned char spare[16];
    /* Original ignores ReadSpare's return. Failure may leave this automatic
     * buffer unproduced; that failure domain remains explicitly OPEN. */
    (void)native_fs_Nand0ReadSpare(block<<5,spare);
    for(unsigned i=0;i<16;++i)if(spare[i]!=0xffu)return -1;
    return 0;
}
NAND_FN(native_fs_Nand0CheckBad)
int native_fs_Nand0CheckBad(unsigned block)
{
    unsigned char spare[16];
    unsigned sector=block<<5;
    (void)native_fs_Nand0ReadSpare(sector,spare);
    if(spare[5]!=0xffu)return -1;
    (void)native_fs_Nand0ReadSpare(sector+1u,spare);
    return spare[5]==0xffu?0:-1;
}

/* Row is the physical large-page row, not the API's 512-byte sector. CE is
 * controlled by the complete caller and remains asserted between rows. */
static __attribute__((always_inline)) inline void begin_spare_page1(unsigned row)
{
    physical_atomic_set(0x402d9u,4);
    NB(0x4000000u)=0;
    physical_atomic_clear(0x402d9u,4);
    physical_atomic_set(0x402d9u,5);
    NB(0x4000000u)=0;
    NB(0x4000000u)=8;
    NB(0x4000000u)=(unsigned char)row;
    NB(0x4000000u)=(unsigned char)(row>>8);
    NB(0x4000000u)=(unsigned char)(row>>16);
    physical_atomic_clear(0x402d9u,5);
    physical_atomic_set(0x402d9u,4);
    NB(0x4000000u)=0x30;
    physical_atomic_clear(0x402d9u,4);
}
NAND_FN(native_fs_Nand1CheckBlank)
int native_fs_Nand1CheckBlank(unsigned block)
{
    physical_atomic_clear(0x300022u,1);
    for(unsigned page=0;page<64;++page){
        begin_spare_page1((block<<6)+page);
        if(native_fs_Nand1WaitReady(600)==-1){physical_atomic_set(0x300022u,1);return -1;}
        for(unsigned byte=0;byte<64;++byte){
            unsigned value=NB(0x4000000u);
            if(value!=0xffu){physical_atomic_set(0x300022u,1);return -1;}
        }
    }
    physical_atomic_set(0x300022u,1);
    return 0;
}
NAND_FN(native_fs_Nand1CheckBad)
int native_fs_Nand1CheckBad(unsigned block)
{
    physical_atomic_clear(0x300022u,1);
    begin_spare_page1(block<<6);
    if(native_fs_Nand1WaitReady(600)==-1){physical_atomic_set(0x300022u,1);return -1;}
    unsigned marker=NB(0x4000000u);
    if(marker!=0xffu){physical_atomic_set(0x300022u,1);return -1;}
    begin_spare_page1((block<<6)|1u);
    if(native_fs_Nand1WaitReady(600)==-1){physical_atomic_set(0x300022u,1);return -1;}
    marker=NB(0x4000000u);
    physical_atomic_set(0x300022u,1);
    return marker==0xffu?0:-1;
}
