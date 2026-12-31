/* SPDX-License-Identifier: Apache-2.0
 * Byte layout consumed by the original FAT volume code. All multibyte
 * fields are little-endian byte arrays, including odd-address fields.
 * The caller still supplies a raw sector and need not provide alignment.
 */
#ifndef NATIVE_FS_BOOT_RECORDS_H
#define NATIVE_FS_BOOT_RECORDS_H
#include <stddef.h>

typedef struct {
    unsigned char jump[3], oem[8], sector_bytes[2], sectors_per_cluster;
    unsigned char reserved_sectors[2], fat_copies, root_entries[2], sectors16[2];
    unsigned char media, fat_sectors[2], sectors_per_track[2], heads[2];
    unsigned char hidden[4], sectors32[4], drive, reserved, signature;
    unsigned char serial[4], label[11], identifier[8], boot_area[448], trailer[2];
} NativeFatBoot;

typedef struct {
    unsigned char active, first_chs[3], kind, end_head;
    unsigned char end_sector_cylinder, end_cylinder;
    unsigned char start[4], sectors[4];
} NativeFatPartition;
typedef struct {
    unsigned char header[446];
    NativeFatPartition partition[4];
    unsigned char trailer[2];
} NativeFatMBR;
enum {
    FS_BOOT_SECTOR_BYTES = sizeof(NativeFatBoot),
    FS_BOOT_LBA = 32,
    FS_PARTITION_FAT12 = 1, FS_PARTITION_FAT16 = 6, FS_PARTITION_FAT32 = 11
};
#define FS_BPB(field) offsetof(NativeFatBoot,field)
#define FS_MBR_PART0(field) offsetof(NativeFatMBR,partition[0].field)
_Static_assert(FS_BOOT_SECTOR_BYTES==512 && FS_BPB(jump)==0 &&
               FS_BPB(sectors_per_cluster)==13 && FS_BPB(reserved_sectors)==14 &&
               FS_BPB(fat_copies)==16 && FS_BPB(root_entries)==17 &&
               FS_BPB(sectors16)==19 && FS_BPB(fat_sectors)==22 &&
               FS_BPB(sectors32)==32 && FS_BPB(label)==43 && FS_BPB(trailer)==510,
               "FAT BPB and boot sector");
_Static_assert(sizeof(NativeFatMBR)==512 && sizeof(NativeFatPartition)==16 &&
               FS_MBR_PART0(end_sector_cylinder)==452 && FS_MBR_PART0(end_cylinder)==453 &&
               FS_MBR_PART0(sectors)==458,"first partition entry");
#endif
