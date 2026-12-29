/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_FS_NAND_TRANSFER_H
#define NATIVE_FS_NAND_TRANSFER_H
#include "native_fs_nand_address.h"
#include "physical_read_cpu.h"

/* Controller data port while CLE is active. The same port carries
 * address cycles and spare data while CLE is clear. */
enum native_fs_nand_command {
    FS_NAND_CMD_READ = 0x00,
    FS_NAND_CMD_PROGRAM_CONFIRM = 0x10,
    FS_NAND_CMD_READ_CONFIRM = 0x30,
    FS_NAND_CMD_COPY_READ_CONFIRM = 0x35,
    FS_NAND_CMD_READ_SPARE = 0x50,
    FS_NAND_CMD_ERASE = 0x60,
    FS_NAND_CMD_STATUS = 0x70,
    FS_NAND_CMD_PROGRAM = 0x80,
    FS_NAND_CMD_COPY_DESTINATION = 0x85,
    FS_NAND_CMD_COPY_SMALL_PAGE = 0x8a,
    FS_NAND_CMD_ERASE_CONFIRM = 0xd0
};
enum native_fs_nand_cycle {
    FS_NAND_STATUS_FAILED = 1,
    FS_NAND_ERASED_BYTE = 0xff,
    FS_NAND0_BLOCK_SHIFT = 5,
    FS_NAND1_BLOCK_SHIFT = 8,
    FS_NAND1_ROW_SHIFT = 6,
    FS_NAND1_PAGE_SHIFT = 2,
    FS_NAND0_LAST_RESERVED_BLOCK = 0x13f,
    FS_NAND1_LAST_RESERVED_BLOCK = 0x27
};
_Static_assert((1u << FS_NAND1_PAGE_SHIFT)==FS_NAND_SECTORS_PER_PAGE1 &&
               FS_NAND1_BLOCK_SHIFT==FS_NAND1_ROW_SHIFT+FS_NAND1_PAGE_SHIFT,
               "family 1 sector, page and block units");
_Static_assert(((FS_NAND0_LAST_RESERVED_BLOCK+1u)<<FS_NAND0_BLOCK_SHIFT)==10240u &&
               ((FS_NAND1_LAST_RESERVED_BLOCK+1u)<<FS_NAND1_BLOCK_SHIFT)==10240u,
               "original per-family first writable sector");

/* The launch and poll sequence is shared by reads and programs.
 * Callers retain control of PSR, ECC, direction and chip select. The
 * return value is the original remaining count, including the adjustment
 * on the successful branch. */
static __attribute__((always_inline)) inline unsigned fs_nand_launch_dma(void)
{
    physical_atomic_set(FS_REG_ADDR(FS_DMA.run),0);
    physical_atomic_set(FS_REG_ADDR(FS_DMA_REQUEST),2);
    unsigned remaining=FS_NAND_DMA_POLLS;
    while(remaining){
        unsigned busy=FS_DMA.run&1u;
        --remaining;
        if(!busy){++remaining;break;}
    }
    return remaining;
}
#endif
