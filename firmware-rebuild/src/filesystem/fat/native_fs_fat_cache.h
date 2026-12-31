/* SPDX-License-Identifier: Apache-2.0
 * FAT12/16 cache operations shared by native lookup and mutation.
 * These helpers are inlined into the original two independent functions.
 */
#ifndef NATIVE_FS_FAT_CACHE_H
#define NATIVE_FS_FAT_CACHE_H
#include "fs_traversal_abi.h"

enum {
    FS_FAT_CACHE_COUNT = sizeof(native_fs_fat_cache) / sizeof(native_fs_fat_cache[0]),
    FS_FAT12_KIND = 1,
    FS_FAT_SECTOR_BITS = 9,
    FS_FAT_SECTOR_BYTES = 1u << FS_FAT_SECTOR_BITS,
    FS_FAT16_ENTRIES = FS_FAT_SECTOR_BYTES / sizeof(ft_u16),
    FS_FAT_READ_ERROR = 197,
    FS_FAT_WRITE_ERROR = 198
};
_Static_assert(FS_FAT_CACHE_COUNT == 8 && FS_FAT16_ENTRIES == 256, "native FAT cache ABI");

static inline __attribute__((always_inline))
unsigned fat12_byte_index(unsigned cluster)
{
    /* Odd entries start at the high nibble of a shared byte. */
    return cluster * 3u / 2u;
}

/* Do not publish a new sector key, clear dirty, or bump the hit counter
 * here. The read and write paths do so at different points. Both access
 * physical drive zero even when the caller supplied another cache tag. */
/* This return belongs to the caller. Use a local pointer, a sector number
 * and a constant failure result. A separate inline function changes the
 * C33 code layout and the mutation path returns a pointer, not a status. */
#define FAT_CACHE_REFILL_OR_RETURN(slot,sector_no,failure) do { \
    if ((slot)->dirty == 1) { \
        if (native_fs_block_write(0, (slot)->sector, 1, (slot)->buffer) == -1) { \
            native_fs_fat_errno = FS_FAT_WRITE_ERROR; \
            return (failure); \
        } \
        if (native_fs_first_fat != native_fs_second_fat && \
            native_fs_block_write(0, (slot)->sector + native_fs_sectors_per_fat, \
                                  1, (slot)->buffer) == -1) { \
            native_fs_fat_errno = FS_FAT_WRITE_ERROR; \
            return (failure); \
        } \
    } \
    if (native_fs_block_read(0, (sector_no), 1, (slot)->buffer) == -1) { \
        native_fs_fat_errno = FS_FAT_READ_ERROR; \
        return (failure); \
    } \
} while (0)
#endif
