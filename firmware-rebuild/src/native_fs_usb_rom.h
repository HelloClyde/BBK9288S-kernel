/* SPDX-License-Identifier: Apache-2.0
 * Constants of the original file name converter and USB mass storage.
 * The initializer is generated from the locally supplied, pinned KNL.
 * This file holds no code page, device identity, or sector contents.
 */
#ifndef NATIVE_FS_USB_ROM_H
#define NATIVE_FS_USB_ROM_H
#include "fs_name_abi.h"
#undef FN
#include "usb_control_abi.h"
#undef FN

struct NativeNlsTable {
    const fn_u16 *data;
    fn_u32 bytes;
    fn_u32 input_bytes, output_bytes;
    fn_u32 layout;
};
_Static_assert(sizeof(struct NativeNlsTable)==20,"NLS header before count");
_Static_assert(offsetof(struct NativeNlsTable,bytes)==4,"NLS byte capacity");
_Static_assert(offsetof(struct NativeNlsTable,layout)==16,"NLS mapping layout");
/* Reader names and exact scalar types come from fs_name_abi.h. */
extern const struct NativeNlsTable native_fs_nls_ucs_header,native_fs_nls_oem_header;
extern const fn_u32 native_fs_nls_ucs_reserved[2];
extern const fn_range native_fs_nls_ucs_ranges[10],native_fs_nls_oem_ranges[10];
extern const fn_u16 native_fs_nls_ucs_data[27320],native_fs_nls_oem_data[23940];

/* Keep the byte-array API of the firmware. The alternate interface uses
 * a 32-bit, little-endian ROM pointer at +12, outside the nine wire bytes. */
extern const u8 native_usb_inquiry_data[36],native_usb_mode_pages[72];
extern const u8 native_usb_device_descriptor[20],native_usb_config_descriptor[28];
extern const u8 native_usb_alternate_descriptors[16];
struct NativeUsbStrings {
    u8 language[4];
    u8 manufacturer[20];
    u8 product[84];
    u8 revision[20];
};
_Static_assert(sizeof(struct NativeUsbStrings)==128,"USB string storage");
_Static_assert(offsetof(struct NativeUsbStrings,revision)==108,"revision string");
extern const struct NativeUsbStrings native_usb_string_descriptors;

/* Historical FAT12 image. The client for this template is not established.
 * Preserve the sector as opaque data. Neither execute nor install it. */
struct NativeVolumeTemplate {
    u8 sector[512];
    u8 zero_area[7][512];
    u8 label_entry[32];
};
_Static_assert(sizeof(struct NativeVolumeTemplate)==4128,"volume template");
_Static_assert(offsetof(struct NativeVolumeTemplate,label_entry)==4096,"label offset");
extern const struct NativeVolumeTemplate native_volume_template;

/* A 91-way dense switch inside the old BOT command handler, not the public
 * vector of function pointers. Keep addresses as integers, never callbacks. */
extern const u32 native_old_usb_bot[91];
#endif
