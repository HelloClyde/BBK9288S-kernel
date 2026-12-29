/* SPDX-License-Identifier: Apache-2.0 */
/* Private complete original physical-media initialization and FTL scan. */
#ifndef NATIVE_FS_PHYSICAL_INIT_DRAFT_H
#define NATIVE_FS_PHYSICAL_INIT_DRAFT_H
#include "native_fs_spare.h"
#include "native_runtime.h"
#include "native_fs_ecc_parity.h"
#include "native_runtime_bytes.h"
#include "native_fs_nand_operations.h"
typedef struct {
    unsigned short device_id,family;
    unsigned sectors_per_block,sector_shift,usable_blocks;
    unsigned copyback_capable,geometry_word20;
} native_fs_nand_geometry;
typedef struct {
    union { unsigned char spare[16]; native_fs_spare record; };
    unsigned free_blocks,mapped_blocks,first_sector;
} native_fs_map_scan_frame;
_Static_assert(sizeof(unsigned)==4 && sizeof(void*)==4,"actual C33 word");
_Static_assert(sizeof(native_fs_nand_operations)==40 &&
 __builtin_offsetof(native_fs_nand_operations,check_bad)==8 &&
 __builtin_offsetof(native_fs_nand_operations,check_blank)==12 &&
 __builtin_offsetof(native_fs_nand_operations,erase_block)==16 &&
 __builtin_offsetof(native_fs_nand_operations,read_data)==20 &&
 __builtin_offsetof(native_fs_nand_operations,program_data)==24 &&
 __builtin_offsetof(native_fs_nand_operations,read_spare)==28 &&
 __builtin_offsetof(native_fs_nand_operations,program_spare)==32 &&
 __builtin_offsetof(native_fs_nand_operations,copy_back)==36,"actual RAM2308B90 ten distinct typed slots");
_Static_assert(sizeof(native_fs_nand_geometry)==24 &&
 __builtin_offsetof(native_fs_nand_geometry,family)==2 &&
 __builtin_offsetof(native_fs_nand_geometry,sectors_per_block)==4 &&
 __builtin_offsetof(native_fs_nand_geometry,sector_shift)==8 &&
 __builtin_offsetof(native_fs_nand_geometry,usable_blocks)==12 &&
 __builtin_offsetof(native_fs_nand_geometry,copyback_capable)==16 &&
 __builtin_offsetof(native_fs_nand_geometry,geometry_word20)==20,"original nine descriptors stride24");
_Static_assert(sizeof(native_fs_map_scan_frame)==28 &&
 __builtin_offsetof(native_fs_map_scan_frame,free_blocks)==16 &&
 __builtin_offsetof(native_fs_map_scan_frame,mapped_blocks)==20 &&
 __builtin_offsetof(native_fs_map_scan_frame,first_sector)==24,"complete original MapScan local frame28");
#include "native_fs_physical_io.h"
int native_fs_ScanPhysicalMap(void);
/* These providers belong to the separately recovered Read7/Protocol18 family.
 * Declarations are real typed edges, never implementations or native casts. */
#define NATIVE_FS_DECLARE_FAMILY(n) \
 int native_fs_Nand##n##Noop0(void); \
 int native_fs_Nand##n##Noop1(void); \
 int native_fs_Nand##n##CheckBad(unsigned); \
 int native_fs_Nand##n##CheckBlank(unsigned); \
 int native_fs_Nand##n##EraseBlock(unsigned); \
 int native_fs_Nand##n##ReadData(unsigned,unsigned char*); \
 int native_fs_Nand##n##ProgramData(unsigned,const unsigned char*); \
 int native_fs_Nand##n##ReadSpare(unsigned,unsigned char*); \
 int native_fs_Nand##n##ProgramSpare(unsigned,const unsigned char*); \
 int native_fs_Nand##n##CopyBack(unsigned,unsigned,unsigned)
NATIVE_FS_DECLARE_FAMILY(0);
NATIVE_FS_DECLARE_FAMILY(1);
#undef NATIVE_FS_DECLARE_FAMILY
extern native_fs_nand_operations const native_fs_nand_operation_families[2];
extern native_fs_nand_geometry const native_fs_nand_geometries[9];
#endif
