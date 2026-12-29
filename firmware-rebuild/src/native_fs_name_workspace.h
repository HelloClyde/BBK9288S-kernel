/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_FS_NAME_WORKSPACE_H
#define NATIVE_FS_NAME_WORKSPACE_H
#include "native_fs_fat_names.h"

/* Twenty complete LFN fragments fit in the reader's scratch area.
 * Paths use the same byte capacity, but the path routines count bytes,
 * including separators, in their original OEM encoding. */
enum {
    FS_LFN_WORK_FRAGMENTS = 20,
    FS_NAME_DATA_BYTES = FS_LFN_WORK_FRAGMENTS * FS_LFN_UNITS * 2,
    FS_NAME_LAST_BYTE = FS_NAME_DATA_BYTES - 1,
    FS_ROOT_LAST_SLOT_OFFSET = FS_DIRECTORY_SECTOR_BYTES - FS_ENTRY_BYTES,
    FS_PARENT_CLUSTER_OFFSET = FS_ENTRY_BYTES + FS_SHORT(first_cluster),
    FS_ATTR_READ_ONLY = 0x01,
    FS_ATTR_ARCHIVE = 0x20,
    FS_PATH_TOO_LONG = 52
};

/* A final, completely filled fragment still gets two zero bytes. Only
 * the payload is exposed as ff_name. Use a byte layout even for UCS
 * code units, preserving odd addresses and the original access widths. */
typedef struct {
    unsigned char data[FS_NAME_DATA_BYTES];
    unsigned char terminator[2];
} NativeFatNameWorkspace;
_Static_assert(FS_NAME_LAST_BYTE == 519 &&
               offsetof(NativeFatNameWorkspace,terminator) == 520 &&
               sizeof(NativeFatNameWorkspace) == 522, "FAT name scratch layout");
/* Slot 15 ends a root sector. The second entry, '..', starts at 32
 * in the first cluster of a subdirectory. */
_Static_assert(FS_ROOT_LAST_SLOT_OFFSET == 480 &&
               FS_PARENT_CLUSTER_OFFSET == 58, "FAT directory positions");
#endif
