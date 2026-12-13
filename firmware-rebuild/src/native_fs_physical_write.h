/* Private complete FTL write policies; protocol implementations remain typed OPEN. */
#ifndef NATIVE_FS_PHYSICAL_WRITE_DRAFT_H
#define NATIVE_FS_PHYSICAL_WRITE_DRAFT_H
#include "native_fs_ecc_parity.h"
#include "native_runtime.h"
unsigned native_runtime_memset(unsigned,unsigned,unsigned);
#include "native_fs_nand_operations.h"
typedef native_fs_nand_block_proc native_fs_ftl_block_proc;
typedef native_fs_nand_read_proc native_fs_ftl_read_proc;
typedef native_fs_nand_program_proc native_fs_ftl_program_proc;
typedef native_fs_nand_copyback_proc native_fs_ftl_copyback_proc;
typedef native_fs_nand_operations native_fs_ftl_slots;
_Static_assert(sizeof(native_fs_ftl_slots)==40 &&
 __builtin_offsetof(native_fs_ftl_slots,check_blank)==12 &&
 __builtin_offsetof(native_fs_ftl_slots,program_data)==24 &&
 __builtin_offsetof(native_fs_ftl_slots,program_spare)==32 &&
 __builtin_offsetof(native_fs_ftl_slots,copy_back)==36,"actual original callback RAM2308B90");
typedef struct {
    unsigned char workspace[816];
    unsigned input_start,logical_block,old_or_allocated_block,replacement_block;
    unsigned encoded_parity,first_offset,last_offset,source_block_sector;
    unsigned current_input,rewrite_damage,saved_ecc0_plain,saved_ecc1_plain;
    unsigned saved_ecc0_smallcopyback,aligned_first,aligned_after;
    unsigned saved_ecc0_largecopyback,saved_ecc1_largecopyback;
} native_fs_write_frame;
_Static_assert(sizeof(native_fs_write_frame)==884 &&
 __builtin_offsetof(native_fs_write_frame,input_start)==816 &&
 __builtin_offsetof(native_fs_write_frame,current_input)==848 &&
 __builtin_offsetof(native_fs_write_frame,saved_ecc1_largecopyback)==880,"complete original local frame884");
int native_fs_WritePhysicalRange(unsigned,unsigned,unsigned);
unsigned native_fs_FindFreePhysicalBlock(unsigned old_block);
int native_fs_MarkRejectedPhysicalBlock(unsigned block);
#endif
