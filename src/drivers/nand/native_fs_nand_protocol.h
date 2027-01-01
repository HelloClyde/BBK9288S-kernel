/* Private original protocol contracts; no new public SDK slot or live table. */
#ifndef NATIVE_FS_NAND_PROTOCOL_DRAFT_H
#define NATIVE_FS_NAND_PROTOCOL_DRAFT_H
#include "native_fs_physical_read.h"
int native_fs_Nand0Noop0(void);
int native_fs_Nand0Noop1(void);
int native_fs_Nand1Noop0(void);
int native_fs_Nand1Noop1(void);
int native_fs_Nand0ReadStatus(unsigned char *status_output);
int native_fs_Nand1ReadStatus(unsigned char *status_output);
int native_fs_Nand0CheckBad(unsigned block);
int native_fs_Nand1CheckBad(unsigned block);
int native_fs_Nand0CheckBlank(unsigned block);
int native_fs_Nand1CheckBlank(unsigned block);
int native_fs_Nand0EraseBlock(unsigned block);
int native_fs_Nand1EraseBlock(unsigned block);
int native_fs_Nand0ProgramData(unsigned sector,const unsigned char *input);
int native_fs_Nand1ProgramData(unsigned sector,const unsigned char *input);
int native_fs_Nand0ProgramSpare(unsigned sector,const unsigned char *input);
int native_fs_Nand1ProgramSpare(unsigned sector,const unsigned char *input);
int native_fs_Nand0CopyBack(unsigned destination_sector,unsigned source_sector,unsigned count);
int native_fs_Nand1CopyBack(unsigned destination_sector,unsigned source_sector,unsigned count);
#endif
