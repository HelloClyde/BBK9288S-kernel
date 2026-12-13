/* Private original NAND read contracts. Static draft, not installed/executed. */
#ifndef NATIVE_FS_PHYSICAL_READ_DRAFT_H
#define NATIVE_FS_PHYSICAL_READ_DRAFT_H
#include "native_fs_ecc_parity.h"
#include "native_fs_nand_operations.h"
typedef native_fs_nand_read_proc native_fs_physical_read_proc;
typedef struct {
    native_fs_physical_read_proc read_data;
    native_fs_nand_program_proc program_data;
    native_fs_physical_read_proc read_spare;
} native_fs_physical_read_slots;
typedef struct {native_fs_physical_read_proc read_data,read_spare;} native_fs_physical_read_family;
_Static_assert(sizeof(unsigned)==4 && sizeof(void*)==4,"actual C33 word/pointer");
_Static_assert(sizeof(native_fs_physical_read_slots)==12 &&
    __builtin_offsetof(native_fs_physical_read_slots,read_spare)==8,"actual slots2308BA4/2308BAC");
_Static_assert(sizeof(native_fs_physical_read_family)==8,"two actual typed read providers");
int native_fs_ReadPhysicalSector(unsigned logical_sector,unsigned output_address);
int native_fs_Nand0ReadData(unsigned,unsigned char *);
int native_fs_Nand1ReadData(unsigned,unsigned char *);
int native_fs_Nand0ReadSpare(unsigned,unsigned char *);
int native_fs_Nand1ReadSpare(unsigned,unsigned char *);
int native_fs_Nand0WaitReady(unsigned raw_limit);
int native_fs_Nand1WaitReady(unsigned raw_limit);
#endif
