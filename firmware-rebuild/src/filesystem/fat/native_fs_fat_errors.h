/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_FS_FAT_ERRORS_H
#define NATIVE_FS_FAT_ERRORS_H

/* Codes stored in the factory FAT status word. They are distinct from
 * API return values and the separate path status. Preserve existing call
 * sites, including errors overwritten by a higher layer on return. */
enum native_fs_fat_status {
    FS_FAT_OK = 0,
    FS_FAT_NO_MEMORY = 1,
    FS_FAT_INVALID_DRIVE = 9,
    FS_FAT_NOT_INITIALIZED = 16,
    FS_FAT_FILE_SLOT_UNAVAILABLE = 17,
    FS_FAT_LOOKUP_FAILED = 18,
    FS_FAT_CREATE_FAILED = 19,
    FS_FAT_STAT_FILE_UNAVAILABLE = 20,
    FS_FAT_DIRECTORY_OPERATION_FAILED = 21,
    FS_FAT_NO_FREE_CLUSTER = 32,
    FS_FAT_DIRECTORY_EXISTS = 48,
    FS_FAT_DIRECTORY_NOT_REMOVABLE = 49,
    FS_FAT_RENAME_DEST_EXISTS = 81,
    FS_FAT_CROSS_DRIVE_RENAME = 82,
    FS_FAT_MOUNT_FAILED = 193,
    FS_FAT_BOOT_SECTOR_FAILED = 194,
    FS_FAT_READ_FAILED = 197,
    FS_FAT_WRITE_FAILED = 198,
    FS_FAT_SHORT_NAME_LIMIT = 199,
    FS_FAT_CLUSTER_CACHE_FAILED = 200,
    FS_FAT_DIRECTORY_CACHE_FAILED = 202,
    FS_FAT_ALLOCATION_TABLE_CACHE_FAILED = 204,
    FS_FAT_FLUSH_FAILED = 208,
    FS_FAT_NO_DIRECTORY_SECTOR = 209,
};

#endif
