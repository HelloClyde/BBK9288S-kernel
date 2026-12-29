/* SPDX-License-Identifier: Apache-2.0
 * The root directory iterator advances one 512-byte sector at a time.
 * In a subdirectory use the mounted cluster size. All on-disk short and
 * long directory records have the same stride.
 */
#ifndef NATIVE_FS_FAT_NAMES_H
#define NATIVE_FS_FAT_NAMES_H
#include "native_fs_directory_records.h"

enum native_fat_directory_unit {
    FS_ENTRY_SHIFT = 5,
    FS_DIRECTORY_SECTOR_BYTES = 512,
    FS_DIRECTORY_ENTRIES_PER_SECTOR = FS_DIRECTORY_SECTOR_BYTES / FS_ENTRY_BYTES,
    FS_STEM_BYTES = sizeof(((NativeFatEntry *)0)->stem),
    FS_EXTENSION_BYTES = sizeof(((NativeFatEntry *)0)->extension),
    FS_RESERVED_TO_WRITE_TIME = FS_SHORT(write_time) - FS_SHORT(reserved)
};

/* In a short name only the first E5 byte is escaped as 05 when stored.
 * Unescaped E5 on disk marks a deleted slot. */
enum native_fat_short_initial {
    FS_SHORT_E5_ESCAPE = 0x05,
    FS_FAT_DELETED = 0xe5
};

/* LFN layout is 5, 6 and 2 little-endian code units. Keep both bytes
 * individually addressable, as the fields can be unaligned. */
enum native_fat_fragment_size {
    FS_LFN_FIRST_BYTES = sizeof(((NativeFatLongName *)0)->first),
    FS_LFN_MIDDLE_BYTES = sizeof(((NativeFatLongName *)0)->middle),
    FS_LFN_LAST_BYTES = sizeof(((NativeFatLongName *)0)->last),
    FS_LFN_MIDDLE_START = FS_LFN_FIRST_BYTES / 2,
    FS_LFN_LAST_START = FS_LFN_MIDDLE_START + FS_LFN_MIDDLE_BYTES / 2,
    FS_LFN_UNITS = FS_LFN_LAST_START + FS_LFN_LAST_BYTES / 2
};

_Static_assert((1 << FS_ENTRY_SHIFT) == FS_ENTRY_BYTES &&
               FS_DIRECTORY_ENTRIES_PER_SECTOR == 16, "root directory units");
_Static_assert(FS_STEM_BYTES == 8 && FS_EXTENSION_BYTES == 3 &&
               FS_RESERVED_TO_WRITE_TIME == 10, "short entry fields");
_Static_assert(FS_LFN_MIDDLE_START == 5 && FS_LFN_LAST_START == 11 &&
               FS_LFN_UNITS == 13, "long entry fields");
#endif
