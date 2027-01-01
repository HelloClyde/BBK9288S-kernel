/* SPDX-License-Identifier: Apache-2.0 - original FS read/seek service. */
#ifndef PRIVATE_FS_READ_ABI_H
#define PRIVATE_FS_READ_ABI_H
#include "fs_stream_abi.h"
unsigned native_fs_fread_core(ft_u32,unsigned,unsigned,ft_fat_file*);
unsigned long native_fs_fread(void*,unsigned long,unsigned long,struct u_FAT_FILE*);
long native_fs_fseek(struct u_FAT_FILE*,long,int);
#endif
