/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_FS_BLOCK_MAPS_H
#define NATIVE_FS_BLOCK_MAPS_H
#include "native_boot_io.h"

/* Both live tables contain halfwords. The forward table maps a logical
 * block to a physical one. The reverse table contains encoded logical
 * numbers and the scan sentinels below. Reload the pointer after each
 * original call site that can change the storage state. */
typedef volatile unsigned short *native_fs_block_map;
#define FS_STORAGE_VIEW (*(volatile struct StorageState *)BBK_STORAGE_RAM)
_Static_assert(BBK_STORAGE_RAM+__builtin_offsetof(struct StorageState,scratch)==BBK_IO_STORAGE_SCRATCH &&
               __builtin_types_compatible_p(__typeof__(&FS_STORAGE_VIEW.scratch),volatile unsigned *),
               "page workspace address slot");
#define FS_FORWARD_MAP ((native_fs_block_map)FS_STORAGE_VIEW.logical_map)
#define FS_REVERSE_MAP ((native_fs_block_map)FS_STORAGE_VIEW.physical_map)
/* Integer byte additions keep C33 wrapping semantics for malformed
 * records and never depend on a compiler-assumed array extent. */
#define FS_MAP_OFFSET(base,offset) (*(volatile unsigned short *)((unsigned)(base)+(offset)))
#define FS_MAP_ENTRY(base,index) FS_MAP_OFFSET((base),(index)*sizeof(unsigned short))
#define FS_PHYSICAL_SLOT(block) FS_MAP_ENTRY(FS_REVERSE_MAP,(block))
/* Parity is carried in the low bit. The original logical lookup takes
 * the even low-halfword offset, including bit 15, without sign extension. */
#define FS_PARITY_SLOT(code) FS_MAP_OFFSET(FS_FORWARD_MAP,(unsigned)(code)&0xfffeu)

#define FS_BLOCK_FREE 0xffffu
#define FS_BLOCK_REJECTED 0xffeeu
#define FS_ALLOCATION_FAILED FS_BLOCK_FREE
#define FS_COPYBACK_PLANE_TAG 0x80000000u
#define FS_ERASED_ECC24 0x00ffffffu
#define FS_COPYBACK_PAGE 0x5a

_Static_assert(sizeof(native_fs_block_map)==4 &&
               sizeof(*FS_FORWARD_MAP)==2 && sizeof(*FS_REVERSE_MAP)==2,
               "C33 map word and halfword sizes");
_Static_assert(BBK_STORAGE_RAM+__builtin_offsetof(struct StorageState,logical_map)==BBK_IO_STORAGE_LOGICAL_MAP &&
               BBK_STORAGE_RAM+__builtin_offsetof(struct StorageState,physical_map)==BBK_IO_STORAGE_PHYSICAL_MAP,
               "map pointer source slots");
_Static_assert((~FS_COPYBACK_PLANE_TAG)==0x7fffffffu &&
               FS_BLOCK_REJECTED-1u==0xffedu,"allocation tag and scan order");
#endif
