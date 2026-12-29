/* SPDX-License-Identifier: Apache-2.0
 * These flags belong to ft_fat_file. The SDK stat mode and FAT
 * directory attributes use different fields and bit assignments.
 */
#ifndef NATIVE_FS_STREAM_FLAGS_H
#define NATIVE_FS_STREAM_FLAGS_H
#include "native_fs_read_stream.h"
enum {
    FS_STREAM_READ_ONLY  = 0,
    FS_STREAM_WRITE_ONLY = 1u << 0,
    FS_STREAM_UPDATE     = 1u << 1,
    FS_STREAM_APPEND     = 1u << 2,
    FS_STREAM_CREATE     = 1u << 3,
    FS_STREAM_TRUNCATE   = 1u << 4,
    FS_STREAM_TEXT       = 1u << 6,
    FS_STREAM_BINARY     = 1u << 7,
    FS_STREAM_ERROR      = 1u << 12,
    FS_STREAM_DIRTY      = 1u << 14,
    FS_STREAM_ACCESS     = FS_STREAM_WRITE_ONLY | FS_STREAM_UPDATE,
    FS_STREAM_ENCODING   = FS_STREAM_TEXT | FS_STREAM_BINARY,
    FS_OPEN_SLOTS        = sizeof(native_fs_file_table)/sizeof(native_fs_file_table[0])
};
_Static_assert((FS_STREAM_WRITE_ONLY|FS_STREAM_CREATE|FS_STREAM_APPEND)==13 &&
               (FS_STREAM_WRITE_ONLY|FS_STREAM_CREATE|FS_STREAM_TRUNCATE)==25 &&
               (FS_STREAM_WRITE_ONLY|FS_STREAM_TRUNCATE)==17 &&
               FS_STREAM_ENCODING==0xc0 && FS_STREAM_ACCESS==3 &&
               FS_STREAM_CLUSTER_LIST==0x100 && FS_STREAM_ERROR==0x1000 &&
               FS_STREAM_EOF==0x2000 && FS_STREAM_DIRTY==0x4000 &&
               FS_OPEN_SLOTS==100,"factory stream flags and slot count");
#endif
