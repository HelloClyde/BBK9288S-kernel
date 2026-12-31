/* SPDX-License-Identifier: Apache-2.0
 * The SDK stream points at the same 80-byte file object as directory
 * lookup. Address expressions preserve byte offsets and original access
 * widths, including the 16-bit read of current_cluster at a 32-bit slot.
 */
#ifndef NATIVE_FS_READ_STREAM_H
#define NATIVE_FS_READ_STREAM_H
#include "fs_first_abi.h"
#include "native_fs_directory_records.h"
enum {
    FS_STREAM_CLUSTER_LIST = 0x100,
    FS_STREAM_EOF = 0x2000,
    FS_STREAM_KEEP_NON_EOF = 0xffffu ^ FS_STREAM_EOF
};
#define FS_STREAM_FIELD(member) offsetof(ft_fat_file,member)
_Static_assert(FS_FILE_ENTRY(first_cluster)==30 && FS_FILE_ENTRY(file_size)==32 &&
               FS_STREAM_FIELD(buffer)==36 && FS_STREAM_FIELD(last_cluster)==50 &&
               FS_STREAM_FIELD(position)==56 && FS_STREAM_FIELD(flags)==62 &&
               FS_STREAM_FIELD(cluster_list)==68 && FS_STREAM_FIELD(current_cluster)==72 &&
               FS_STREAM_FIELD(empty)==76,"FAT stream view");
#endif
