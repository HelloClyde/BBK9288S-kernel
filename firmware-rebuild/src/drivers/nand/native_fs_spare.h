/* SPDX-License-Identifier: Apache-2.0
 * The FTL uses a 16-byte spare record per 512-byte sector. Retain byte
 * accesses even where the two copies encode the same logical block.
 * Physical NAND-family differences stay with the protocol functions.
 */
#ifndef NATIVE_FS_SPARE_H
#define NATIVE_FS_SPARE_H
typedef struct { unsigned char low, high; } native_fs_block_bytes;
/* Stored ECC is low, middle, high. The ECC hardware presents each
 * channel in high, low, middle order. Copy lanes by name. */
typedef struct { unsigned char low, middle, high; } native_fs_spare_ecc_bytes;
typedef union {
    unsigned char raw[16];
    struct {
        unsigned char reserved0, page_state, byte2, scan_guard[2], bad_marker;
        native_fs_block_bytes mapping;
        native_fs_spare_ecc_bytes ecc1;
        native_fs_block_bytes mirror;
        native_fs_spare_ecc_bytes ecc0;
    };
} native_fs_spare;
typedef struct {
    native_fs_spare active;
    unsigned char page_mask[256];
    native_fs_spare first_spare;
    unsigned char sector[512];
    native_fs_spare copy_spare;
} native_fs_page_scratch;
_Static_assert(sizeof(native_fs_spare_ecc_bytes)==3 &&
               __builtin_offsetof(native_fs_spare_ecc_bytes,low)==0 &&
               __builtin_offsetof(native_fs_spare_ecc_bytes,middle)==1 &&
               __builtin_offsetof(native_fs_spare_ecc_bytes,high)==2,"stored ECC order");
_Static_assert(sizeof(native_fs_spare)==16 &&
               __builtin_offsetof(native_fs_spare,page_state)==1 &&
               __builtin_offsetof(native_fs_spare,byte2)==2 &&
               __builtin_offsetof(native_fs_spare,scan_guard)==3 &&
               __builtin_offsetof(native_fs_spare,bad_marker)==5 &&
               __builtin_offsetof(native_fs_spare,mapping)==6 &&
               __builtin_offsetof(native_fs_spare,ecc1)==8 &&
               __builtin_offsetof(native_fs_spare,mirror)==11 &&
               __builtin_offsetof(native_fs_spare,ecc0)==13,"spare byte lanes");
_Static_assert(sizeof(native_fs_page_scratch)==816 &&
               __builtin_offsetof(native_fs_page_scratch,page_mask)==16 &&
               __builtin_offsetof(native_fs_page_scratch,first_spare)==272 &&
               __builtin_offsetof(native_fs_page_scratch,sector)==288 &&
               __builtin_offsetof(native_fs_page_scratch,copy_spare)==800,"write frame");
#endif
