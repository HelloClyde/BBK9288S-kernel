/* Complete original two-family status, marker/blank tests and true no-ops.
 * Commands, addresses, FIFO consumption and loops are ordinary C. */
#include "native_fs_spare.h"
#include "native_fs_nand_address.h"
#include "native_fs_nand_protocol.h"
#include "native_fs_nand_transfer.h"
#define NAND_FN(n) __attribute__((noinline,used,section(".c_" #n)))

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
    if((FS_NAND_PORT.lines&FS_NAND_READY_MASK)==0)return -1; /* No output producer on this path. */
    physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);
    FS_NAND_IO=FS_NAND_CMD_STATUS;
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);
    unsigned status=FS_NAND_IO;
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
    native_fs_spare spare;
    /* Original ignores ReadSpare's return. Failure may leave this automatic
     * buffer unproduced; that failure domain remains explicitly OPEN. */
    (void)native_fs_Nand0ReadSpare(block<<FS_NAND0_BLOCK_SHIFT,spare.raw);
    for(unsigned i=0;i<sizeof(spare);++i)if(spare.raw[i]!=FS_NAND_ERASED_BYTE)return -1;
    return 0;
}
NAND_FN(native_fs_Nand0CheckBad)
int native_fs_Nand0CheckBad(unsigned block)
{
    native_fs_spare spare;
    unsigned sector=block<<FS_NAND0_BLOCK_SHIFT;
    (void)native_fs_Nand0ReadSpare(sector,spare.raw);
    if(spare.bad_marker!=FS_NAND_ERASED_BYTE)return -1;
    (void)native_fs_Nand0ReadSpare(sector+1u,spare.raw);
    return spare.bad_marker==FS_NAND_ERASED_BYTE?0:-1;
}

/* Row is the physical large-page row, not the API's 512-byte sector. CE is
 * controlled by the complete caller and remains asserted between rows. */
static __attribute__((always_inline)) inline void begin_spare_page1(unsigned row)
{
    physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);
    FS_NAND_IO=FS_NAND_CMD_READ;
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);
    physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_ADDRESS);
    fs_nand1_page(row,FS_NAND_PAGE1_BYTES);
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_ADDRESS);
    physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);
    FS_NAND_IO=FS_NAND_CMD_READ_CONFIRM;
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);
}
NAND_FN(native_fs_Nand1CheckBlank)
int native_fs_Nand1CheckBlank(unsigned block)
{
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_SELECT),1);
    for(unsigned page=0;page<64;++page){
        begin_spare_page1((block<<FS_NAND1_ROW_SHIFT)+page);
        if(native_fs_Nand1WaitReady(FS_NAND_READ_LIMIT)==-1){physical_atomic_set(FS_REG_ADDR(FS_NAND_SELECT),1);return -1;}
        for(unsigned byte=0;byte<64;++byte){
            unsigned value=FS_NAND_IO;
            if(value!=FS_NAND_ERASED_BYTE){physical_atomic_set(FS_REG_ADDR(FS_NAND_SELECT),1);return -1;}
        }
    }
    physical_atomic_set(FS_REG_ADDR(FS_NAND_SELECT),1);
    return 0;
}
NAND_FN(native_fs_Nand1CheckBad)
int native_fs_Nand1CheckBad(unsigned block)
{
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_SELECT),1);
    begin_spare_page1(block<<FS_NAND1_ROW_SHIFT);
    if(native_fs_Nand1WaitReady(FS_NAND_READ_LIMIT)==-1){physical_atomic_set(FS_REG_ADDR(FS_NAND_SELECT),1);return -1;}
    unsigned marker=FS_NAND_IO;
    if(marker!=FS_NAND_ERASED_BYTE){physical_atomic_set(FS_REG_ADDR(FS_NAND_SELECT),1);return -1;}
    begin_spare_page1((block<<FS_NAND1_ROW_SHIFT)|1u);
    if(native_fs_Nand1WaitReady(FS_NAND_READ_LIMIT)==-1){physical_atomic_set(FS_REG_ADDR(FS_NAND_SELECT),1);return -1;}
    marker=FS_NAND_IO;
    physical_atomic_set(FS_REG_ADDR(FS_NAND_SELECT),1);
    return marker==FS_NAND_ERASED_BYTE?0:-1;
}
