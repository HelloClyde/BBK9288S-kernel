/* Full two-family read-only protocol bodies. All command/address bytes, DMA,
 * polls and cleanup are ordinary C; only CPU/atomic bit bridges use ASM. */
#include "native_fs_nand_address.h"
#include "native_fs_physical_read.h"
#include "native_fs_nand_transfer.h"
#define NANDREAD_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define NB(a) (*(volatile unsigned char *)(a))

static __attribute__((always_inline)) inline int wait_ready(unsigned raw_limit)
{
    unsigned remaining=raw_limit-1u;
    while(remaining){
        unsigned ready=FS_NAND_PORT.lines&FS_NAND_READY_MASK;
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
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_SELECT),1);
    physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);
}
static __attribute__((always_inline)) inline void begin_addresses(void)
{
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);
    physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_ADDRESS);
}
static __attribute__((always_inline)) inline void confirm_family1(void)
{
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_ADDRESS);
    physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);
    FS_NAND_IO=FS_NAND_CMD_READ_CONFIRM;
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);
}
static __attribute__((always_inline)) inline int read_dma(unsigned char *output)
{
    physical_atomic_set(FS_REG_ADDR(FS_NAND_ECC.completion),0);
    physical_atomic_set(FS_REG_ADDR(FS_NAND_ECC.active),0);
    unsigned saved_psr=physical_begin_nand_read();
    FS_DMA.length.word=0;
    FS_DMA.length.half=FS_NAND_SECTOR_BYTES;
    FS_DMA.length.split.mode=128;
    FS_DMA.source.word=FS_REG_ADDR(FS_NAND_IO);
    unsigned input_flags=FS_DMA.source.split.mode&15u;
    FS_DMA.source.split.mode=(unsigned char)input_flags;
    FS_DMA.destination.word=(unsigned)output;
    physical_atomic_clear(FS_REG_ADDR(FS_DMA.destination.split.mode),7);
    unsigned mode=FS_DMA.destination.split.mode|0x70u;
    FS_DMA.destination.split.mode=(unsigned char)mode;
    unsigned remaining=fs_nand_launch_dma();
    physical_restore_psr(saved_psr);
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_ECC.active),0);
    physical_atomic_set(FS_REG_ADDR(FS_NAND_SELECT),1);
    if(remaining==0)return -1;
    unsigned count=FS_NAND_ECC_POLLS;
    do{
        unsigned ready=FS_NAND_ECC.completion&1u;
        --count; /* Original JRNE.D decrements even when it exits successfully. */
        if(ready)return 0;
    }while(count);
    return -1;
}

NANDREAD_FN(native_fs_Nand0ReadData)
int native_fs_Nand0ReadData(unsigned sector,unsigned char *output)
{
    begin_read();
    FS_NAND_IO=FS_NAND_CMD_READ;
    begin_addresses();
    fs_nand0_sector(sector);
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_ADDRESS);
    if(native_fs_Nand0WaitReady(FS_NAND_READ_LIMIT)==-1){physical_atomic_set(FS_REG_ADDR(FS_NAND_SELECT),1);return -1;}
    return read_dma(output);
}
NANDREAD_FN(native_fs_Nand1ReadData)
int native_fs_Nand1ReadData(unsigned sector,unsigned char *output)
{
    begin_read();
    FS_NAND_IO=FS_NAND_CMD_READ;
    begin_addresses();
    fs_nand1_data(sector);
    confirm_family1();
    if(native_fs_Nand1WaitReady(FS_NAND_READ_LIMIT)==-1){physical_atomic_set(FS_REG_ADDR(FS_NAND_SELECT),1);return -1;}
    return read_dma(output);
}
NANDREAD_FN(native_fs_Nand0ReadSpare)
int native_fs_Nand0ReadSpare(unsigned sector,unsigned char *output)
{
    begin_read();
    FS_NAND_IO=FS_NAND_CMD_READ_SPARE;
    begin_addresses();
    fs_nand0_sector(sector);
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_ADDRESS);
    if(native_fs_Nand0WaitReady(FS_NAND_READ_LIMIT)==-1){physical_atomic_set(FS_REG_ADDR(FS_NAND_SELECT),1);return -1;}
    unsigned address=(unsigned)output;
    for(unsigned count=FS_NAND_SPARE_BYTES;count;--count){unsigned byte=FS_NAND_IO;NB(address)=(unsigned char)byte;++address;}
    physical_atomic_set(FS_REG_ADDR(FS_NAND_SELECT),1);
    return 0;
}
NANDREAD_FN(native_fs_Nand1ReadSpare)
int native_fs_Nand1ReadSpare(unsigned sector,unsigned char *output)
{
    begin_read();
    FS_NAND_IO=FS_NAND_CMD_READ;
    begin_addresses();
    fs_nand1_spare(sector);
    confirm_family1();
    if(native_fs_Nand1WaitReady(FS_NAND_READ_LIMIT)==-1){physical_atomic_set(FS_REG_ADDR(FS_NAND_SELECT),1);return -1;}
    unsigned address=(unsigned)output;
    for(unsigned count=FS_NAND_SPARE_BYTES;count;--count){unsigned byte=FS_NAND_IO;NB(address)=(unsigned char)byte;++address;}
    physical_atomic_set(FS_REG_ADDR(FS_NAND_SELECT),1);
    return 0;
}
