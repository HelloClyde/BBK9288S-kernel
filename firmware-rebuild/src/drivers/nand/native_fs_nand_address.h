/* SPDX-License-Identifier: Apache-2.0
 * Stock controller address cycles. The caller owns CE/ALE and command order.
 * Each store advances one address byte at the same volatile 8-bit port. */
#ifndef NATIVE_FS_NAND_ADDRESS_H
#define NATIVE_FS_NAND_ADDRESS_H

#include "native_fs_bus_registers.h"

enum {
    FS_NAND_SECTOR_BYTES = 512,
    FS_NAND_SPARE_BYTES = 16,
    FS_NAND_SECTORS_PER_PAGE1 = 4,
    FS_NAND_PAGE1_BYTES = FS_NAND_SECTOR_BYTES * FS_NAND_SECTORS_PER_PAGE1,
    /* Controller polling budgets, in iterations. WaitReady pre-decrements. */
    FS_NAND_READ_LIMIT = 600,
    FS_NAND_PROGRAM_LIMIT = 0x1d4c0,
    FS_NAND_ERASE_LIMIT = 0x249f0d,
    FS_NAND_DMA_POLLS = 59,
    FS_NAND_ECC_POLLS = 0x752f
};

#define FS_NAND_ADDRESS_INLINE static __attribute__((always_inline)) inline void
FS_NAND_ADDRESS_INLINE fs_nand_row(unsigned row)
{
    FS_NAND_IO=(unsigned char)row;
    FS_NAND_IO=(unsigned char)(row>>8);
    FS_NAND_IO=(unsigned char)(row>>16);
}

/* Family 0 selects main or spare by command and uses one column byte. */
FS_NAND_ADDRESS_INLINE fs_nand0_sector(unsigned sector)
{
    FS_NAND_IO=0;
    fs_nand_row(sector);
}

/* Family 1 always emits a 16-bit byte column and a 24-bit page number. */
FS_NAND_ADDRESS_INLINE fs_nand1_page(unsigned page,unsigned column)
{
    FS_NAND_IO=(unsigned char)column;
    FS_NAND_IO=(unsigned char)(column>>8);
    fs_nand_row(page);
}
/* Keep the three shifts on the sector number, exactly as on the bus. */
FS_NAND_ADDRESS_INLINE fs_nand1_sector_row(unsigned sector)
{
    FS_NAND_IO=(unsigned char)(sector>>2);
    FS_NAND_IO=(unsigned char)(sector>>10);
    FS_NAND_IO=(unsigned char)(sector>>18);
}
FS_NAND_ADDRESS_INLINE fs_nand1_data(unsigned sector)
{
    FS_NAND_IO=0;
    FS_NAND_IO=(unsigned char)((sector%FS_NAND_SECTORS_PER_PAGE1)*(FS_NAND_SECTOR_BYTES/256));
    fs_nand1_sector_row(sector);
}
FS_NAND_ADDRESS_INLINE fs_nand1_spare(unsigned sector)
{
    FS_NAND_IO=(unsigned char)((sector%FS_NAND_SECTORS_PER_PAGE1)*FS_NAND_SPARE_BYTES);
    FS_NAND_IO=FS_NAND_PAGE1_BYTES/256;
    fs_nand1_sector_row(sector);
}
#undef FS_NAND_ADDRESS_INLINE
#endif
