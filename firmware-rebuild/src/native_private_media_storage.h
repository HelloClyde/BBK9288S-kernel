/* SPDX-License-Identifier: Apache-2.0
 * Two byte-addressed tables in the ROM initialization image. Keep the
 * supplied media bytes private, immutable and in factory order. Their
 * interpretation and any file-processing code are outside this record.
 */
#ifndef NATIVE_PRIVATE_MEDIA_STORAGE_H
#define NATIVE_PRIVATE_MEDIA_STORAGE_H
struct native_media_startup_tables {
    unsigned char position_bytes[0x4000];
    unsigned char width_bytes[0x80];
};
_Static_assert(__builtin_offsetof(struct native_media_startup_tables,width_bytes)==0x4000,
               "media table separation");
_Static_assert(sizeof(struct native_media_startup_tables)==0x4080,"media table extent");
#endif

