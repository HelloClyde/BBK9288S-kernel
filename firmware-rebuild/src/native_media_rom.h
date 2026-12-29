/* SPDX-License-Identifier: Apache-2.0
 * The nine byte arrays are declared by the actual filesystem consumers.
 * No volume contents, strings or test pattern are distributed with the source.
 */
#ifndef NATIVE_MEDIA_ROM_H
#define NATIVE_MEDIA_ROM_H
#include "fs_directory_mutation_abi.h"
#include "fs_volume_abi.h"
#include "fs_attributes_abi.h"
#define ROM_BYTES(name,n) _Static_assert(sizeof(native_fs_##name)==n,#name " byte count")
ROM_BYTES(rename_read_mode,4);
ROM_BYTES(rename_write_mode,4);
ROM_BYTES(count_wildcard,4);
ROM_BYTES(count_slash_wildcard,5);
ROM_BYTES(format_MBR,512);
ROM_BYTES(format_BPB,512);
ROM_BYTES(format_default_label,11);
ROM_BYTES(format_boot_label,11);
ROM_BYTES(month_days,12);
#undef ROM_BYTES
extern const ft_u8 native_fs_calendar_reserved[8];
/* Only the four-byte gap between the geometry and filename tables is
 * established. A stored pointer to its first byte does not establish any
 * larger logical type, or even a four-byte consumer. */
extern const ft_u8 native_scan_anchor_bytes[4];
struct NativeUsbPattern {
    ft_u8 packet[53];
    ft_u8 padding[3];
};
_Static_assert(sizeof(struct NativeUsbPattern)==56,"aligned USB pattern");
/* The bytes match a USB test pattern. No active reader has been proven. */
extern const struct NativeUsbPattern native_usb_test_pattern;
#endif
