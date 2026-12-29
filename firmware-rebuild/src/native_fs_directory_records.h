/* SPDX-License-Identifier: Apache-2.0
 * Stock FAT records. A short entry and each LFN fragment occupy 32
 * bytes. Name fields and unaligned LFN code units are byte sequences.
 * Preserve the original volatile halfword and word operations in the
 * readers and writers instead of copying a whole record by assignment.
 */
#ifndef NATIVE_FS_DIRECTORY_RECORDS_H
#define NATIVE_FS_DIRECTORY_RECORDS_H
#include <stddef.h>
typedef struct {
    unsigned char stem[8], extension[3], attributes;
    unsigned char reserved, create_fraction, create_time[2], create_date[2];
    unsigned char access_date[2], upper_cluster[2], write_time[2], write_date[2];
    unsigned char first_cluster[2], file_size[4];
} NativeFatEntry;
typedef struct {
    unsigned char ordinal, first[10], attributes, type, checksum;
    unsigned char middle[12], reserved_cluster[2], last[4];
} NativeFatLongName;

#define FS_SHORT(member) offsetof(NativeFatEntry,member)
#define FS_LONG(member) offsetof(NativeFatLongName,member)
#define FS_FILE_ENTRY(member) (offsetof(ft_fat_file,entry)+FS_SHORT(member))
enum {
    FS_ENTRY_BYTES = sizeof(NativeFatEntry),
    FS_SHORT_NAME_BYTES = FS_SHORT(attributes),
    FS_LFN_LAST = 0x40, FS_LFN_MASK = 0x3f,
    FS_LFN_ATTRIBUTES = 0x0f,
    FS_ATTR_DIRECTORY = 0x10
};
_Static_assert(FS_ENTRY_BYTES==32 && FS_SHORT(extension)==8 && FS_SHORT(attributes)==11 &&
               FS_SHORT(reserved)==12 && FS_SHORT(create_fraction)==13 &&
               FS_SHORT(create_time)==14 && FS_SHORT(create_date)==16 &&
               FS_SHORT(access_date)==18 && FS_SHORT(upper_cluster)==20,"short name dates");
_Static_assert(FS_SHORT(write_time)==22 && FS_SHORT(write_date)==24 &&
               FS_SHORT(first_cluster)==26 && FS_SHORT(file_size)==28,"FAT metadata");
_Static_assert(sizeof(NativeFatLongName)==32 && FS_LONG(first)==1 &&
               FS_LONG(attributes)==11 && FS_LONG(type)==12 &&
               FS_LONG(checksum)==13 && FS_LONG(middle)==14 &&
               FS_LONG(reserved_cluster)==26 && FS_LONG(last)==28,"LFN byte lanes");
#endif
