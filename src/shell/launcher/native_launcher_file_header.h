/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_LAUNCHER_FILE_HEADER_H
#define NATIVE_LAUNCHER_FILE_HEADER_H
/* The loader reopens the file after validation. This is the second
 * header buffer, shared while the loaded application draws its images.
 * The seek position and resource-table position are absolute file offsets.
 * Leave the other bytes opaque until their consumers are identified. */
struct BbkLauncherFileHeader {
    unsigned char prefix[128];
    struct {
        unsigned char opaque[24];
        unsigned payload_offset;
        unsigned char reserved[4];
        unsigned image_table_offset;
    } resource;
    unsigned char tail[92];
};
_Static_assert(sizeof(struct BbkLauncherFileHeader)==256 &&
               __builtin_offsetof(struct BbkLauncherFileHeader,resource)==128 &&
               __builtin_offsetof(struct BbkLauncherFileHeader,resource.payload_offset)==152 &&
               __builtin_offsetof(struct BbkLauncherFileHeader,resource.image_table_offset)==160,
               "downloaded image descriptor");
extern volatile struct BbkLauncherFileHeader native_launcher_file_header;
#endif
