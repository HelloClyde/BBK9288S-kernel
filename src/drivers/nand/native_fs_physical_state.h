/* SPDX-License-Identifier: Apache-2.0
 * Dynamic NAND operation table and physical geometry. No initializer or
 * storage clearing. Init294 publishes callbacks in the original order. */
#ifndef NATIVE_FS_PHYSICAL_STATE_H
#define NATIVE_FS_PHYSICAL_STATE_H
#include "native_fs_nand_operations.h"
#include <stddef.h>
typedef struct {
    unsigned family;
    /* Initialization publishes full words. Later operations load either
     * the word or its low lane. Each spelling is one volatile access. */
    union { unsigned sectors_per_block; unsigned short sectors_per_block_low; };
    union { unsigned sector_shift; unsigned char sector_shift_low; };
    unsigned usable_blocks, block_limit;
    union { unsigned first_block; unsigned short first_block_low; };
    unsigned last_block, plane_mask;
} native_fs_active_geometry;
extern volatile native_fs_nand_operations native_fs_LiveOperations;
extern volatile native_fs_active_geometry native_fs_ActiveGeometry;
extern volatile unsigned short native_fs_NextBlockCursor;
extern volatile unsigned native_fs_Family0ProgramFlag;
extern volatile unsigned native_fs_device_sectors;
extern volatile unsigned native_usb_storage_busy;
extern volatile unsigned native_fs_format_gate;
/* Layout only, no aggregate or duplicate storage. Device size, USB busy
 * and prefix policy have their own owners. The two bytes after the cursor
 * are unclaimed. The low lanes below alias the full words
 * written at media initialization. */
typedef struct {
    __typeof__(native_fs_LiveOperations) ops;
    __typeof__(native_fs_ActiveGeometry) geometry;
    __typeof__(native_fs_device_sectors) device_sectors;
    __typeof__(native_fs_NextBlockCursor) cursor;
    unsigned char unclaimed[2];
    __typeof__(native_usb_storage_busy) storage_busy;
    __typeof__(native_fs_Family0ProgramFlag) family0_program;
    __typeof__(native_fs_format_gate) prefix_policy;
} native_fs_physical_view;
/* Do not form a 92-byte object at the address of a 40-byte table.
 * The structure above describes offsets only. Each dereference uses the
 * actual volatile type and extent of its separately linked storage owner.
 * The common C33 base keeps the original base-plus-displacement accesses. */
#define FS_BIND_SLOT(field,owner,off,width) \
    _Static_assert(offsetof(native_fs_physical_view,field)==(off) && \
                   sizeof(owner)==(width) && \
                   __builtin_types_compatible_p(__typeof__(&(owner)), \
                   __typeof__(&((volatile native_fs_physical_view *)0)->field)), \
                   "FTL object " #owner)
/* Generated from fixed_ram.SLOTS by typed_fs_physical.storage_owners. */
#define FS_FTL_BASE 0x2308b90u
FS_BIND_SLOT(ops,native_fs_LiveOperations,0,40);
FS_BIND_SLOT(geometry,native_fs_ActiveGeometry,40,32);
FS_BIND_SLOT(device_sectors,native_fs_device_sectors,72,4);
FS_BIND_SLOT(cursor,native_fs_NextBlockCursor,76,2);
FS_BIND_SLOT(storage_busy,native_usb_storage_busy,80,4);
FS_BIND_SLOT(family0_program,native_fs_Family0ProgramFlag,84,4);
FS_BIND_SLOT(prefix_policy,native_fs_format_gate,88,4);
#undef FS_BIND_SLOT
#define FS_SLOT(field) \
    (*(__typeof__(&((volatile native_fs_physical_view *)0)->field)) \
      (FS_FTL_BASE+offsetof(native_fs_physical_view,field)))
_Static_assert(__BYTE_ORDER__==__ORDER_LITTLE_ENDIAN__,"C33 FTL low lanes");
_Static_assert(sizeof(native_fs_active_geometry)==32 &&
               _Alignof(native_fs_active_geometry)==4,"active geometry words");
#define FS_FTL_FIELD(field,off,type) \
    _Static_assert(offsetof(native_fs_physical_view,field)==(off) && \
                   __builtin_types_compatible_p(__typeof__(&FS_SLOT(field)),volatile type *), \
                   "physical state " #field)
FS_FTL_FIELD(geometry.sectors_per_block_low,44,unsigned short);
FS_FTL_FIELD(geometry.sector_shift_low,48,unsigned char);
FS_FTL_FIELD(geometry.first_block_low,60,unsigned short);
FS_FTL_FIELD(device_sectors,72,unsigned);
FS_FTL_FIELD(cursor,76,unsigned short);
FS_FTL_FIELD(storage_busy,80,unsigned);
FS_FTL_FIELD(prefix_policy,88,unsigned);
#undef FS_FTL_FIELD
_Static_assert(sizeof(native_fs_physical_view)==92 &&
               offsetof(native_fs_physical_view,ops)==0,"physical RAM span");
_Static_assert(offsetof(native_fs_physical_view,geometry.family)==40,"geometry.family offset");
_Static_assert(offsetof(native_fs_physical_view,geometry.sectors_per_block)==44,"geometry.sectors_per_block offset");
_Static_assert(offsetof(native_fs_physical_view,geometry.sector_shift)==48,"geometry.sector_shift offset");
_Static_assert(offsetof(native_fs_physical_view,geometry.usable_blocks)==52,"geometry.usable_blocks offset");
_Static_assert(offsetof(native_fs_physical_view,geometry.block_limit)==56,"geometry.block_limit offset");
_Static_assert(offsetof(native_fs_physical_view,geometry.first_block)==60,"geometry.first_block offset");
_Static_assert(offsetof(native_fs_physical_view,geometry.last_block)==64,"geometry.last_block offset");
_Static_assert(offsetof(native_fs_physical_view,geometry.plane_mask)==68,"geometry.plane_mask offset");
_Static_assert(offsetof(native_fs_physical_view,device_sectors)==72,"device_sectors offset");
_Static_assert(offsetof(native_fs_physical_view,cursor)==76,"cursor offset");
_Static_assert(offsetof(native_fs_physical_view,storage_busy)==80,"storage_busy offset");
_Static_assert(offsetof(native_fs_physical_view,family0_program)==84,"family0_program offset");
_Static_assert(offsetof(native_fs_physical_view,prefix_policy)==88,"prefix_policy offset");
#endif
