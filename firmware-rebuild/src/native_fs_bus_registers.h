/* SPDX-License-Identifier: Apache-2.0
 * C33 register views for the stock storage path. Every bus transaction
 * uses the original width. The source and destination mode bytes overlap
 * the top bytes of their address words. Never collapse volatile accesses.
 */
#ifndef NATIVE_FS_BUS_REGISTERS_H
#define NATIVE_FS_BUS_REGISTERS_H

union native_fs_dma_register {
    unsigned word;
    unsigned short half;
    struct { unsigned char lower[3], mode; } split;
};
struct native_fs_dma_channel {
    union native_fs_dma_register length, source, destination;
    unsigned char run;
};
struct native_fs_ecc_bytes {
    unsigned char high, low, middle;
};
struct native_fs_ecc_channel {
    unsigned char setup, completion, active, control;
    struct native_fs_ecc_bytes result[2];
};
struct native_fs_nand_port {
    unsigned char setup, lines, direction, function;
};
enum native_fs_nand_bit {
    FS_NAND_COMMAND = 4, FS_NAND_ADDRESS = 5,
    FS_NAND_READY = 6, FS_NAND_WRITE = 7
};
#define FS_NAND_READY_MASK (1u<<FS_NAND_READY)
#define FS_NAND_PORT (*(volatile struct native_fs_nand_port *)0x402d8u)
#define FS_NAND_IO (*(volatile unsigned char *)0x4000000u)
#define FS_NAND_SELECT (*(volatile unsigned char *)0x300022u)
#define FS_NAND_SELECT_SETUP (*(volatile unsigned char *)0x300023u)
#define FS_NAND_ROUTE (*(volatile unsigned char *)0x300047u)
#define FS_NAND_BANK (*(volatile unsigned char *)0x30004au)
#define FS_NAND_TIMING (*(volatile unsigned char *)0x48120u)
#define FS_NAND_ECC (*(volatile struct native_fs_ecc_channel *)0x300100u)
#define FS_DMA (*(volatile struct native_fs_dma_channel *)0x48240u)
#define FS_DMA_REQUEST (*(volatile unsigned char *)0x4029au)
#define FS_REG_ADDR(reg) ((unsigned)&(reg))

_Static_assert(sizeof(unsigned)==4 && sizeof(void*)==4 && sizeof(unsigned short)==2,
               "C33 register widths");
_Static_assert(sizeof(union native_fs_dma_register)==4 &&
               __builtin_offsetof(union native_fs_dma_register,split.mode)==3,
               "DMA mode byte");
_Static_assert(__builtin_offsetof(struct native_fs_dma_channel,source)==4 &&
               __builtin_offsetof(struct native_fs_dma_channel,destination)==8 &&
               __builtin_offsetof(struct native_fs_dma_channel,run)==12,
               "DMA register stride");
_Static_assert(__builtin_offsetof(struct native_fs_nand_port,lines)==1 &&
               __builtin_offsetof(struct native_fs_nand_port,direction)==2 &&
               __builtin_offsetof(struct native_fs_nand_port,function)==3,
               "NAND port byte layout");
_Static_assert(__builtin_offsetof(struct native_fs_ecc_channel,result[0])==4 &&
               __builtin_offsetof(struct native_fs_ecc_channel,result[1])==7 &&
               sizeof(struct native_fs_ecc_channel)==10,"two ECC byte triples");
#endif
