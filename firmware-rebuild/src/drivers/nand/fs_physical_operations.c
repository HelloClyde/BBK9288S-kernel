/* Exact sealed two-family ten-field initializer, emitted once in C module. */
#include "native_fs_physical_init.h"
#define FAMILY(n) {native_fs_Nand##n##Noop0,native_fs_Nand##n##Noop1, \
 native_fs_Nand##n##CheckBad,native_fs_Nand##n##CheckBlank,native_fs_Nand##n##EraseBlock, \
 native_fs_Nand##n##ReadData,native_fs_Nand##n##ProgramData,native_fs_Nand##n##ReadSpare, \
 native_fs_Nand##n##ProgramSpare,native_fs_Nand##n##CopyBack}
native_fs_nand_operations const native_fs_nand_operation_families[2]={FAMILY(0),FAMILY(1)};
#undef FAMILY
