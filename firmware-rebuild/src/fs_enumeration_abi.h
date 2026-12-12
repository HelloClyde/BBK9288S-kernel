/* SPDX-License-Identifier: Apache-2.0 - iterator continuation/close contracts. */
#ifndef PRIVATE_FS_ENUMERATION_ABI_H
#define PRIVATE_FS_ENUMERATION_ABI_H
#include "fs_traversal_abi.h"
#ifndef _FSYSTEM_H_
struct ffblk {long ff_reserved,ff_fsize;unsigned long ff_attrib;unsigned short ff_ftime,ff_fdate;short ff_drive;unsigned char ff_name[520];int ff_StartLump;};
#endif
typedef struct {short drive;ft_u8 attributes,reserved;int index;ft_u16 cluster,padding;ft_u8 pattern[];} ft_directory_iterator;
_Static_assert(sizeof(struct ffblk)==544 && offsetof(struct ffblk,ff_name)==18 && offsetof(struct ffblk,ff_StartLump)==540,"SDK full ffblk");
_Static_assert(sizeof(ft_directory_iterator)==12 && offsetof(ft_directory_iterator,index)==4 && offsetof(ft_directory_iterator,cluster)==8 && offsetof(ft_directory_iterator,pattern)==12,"native iterator prefix; actual First allocates268 bytes");
extern volatile ft_u32 native_fs_initialized,native_fs_first_root_sector;
extern volatile ft_u16 native_fs_root_sectors,native_fs_end_thresholds[];
extern int native_ros_twai_sem(int,int),native_ros_sig_sem(int);
unsigned native_fs_name_match(const unsigned char*,const void*,unsigned);
void native_fs_short_name_to_text(const unsigned char*,unsigned char*);
void native_fs_name_to_oem(const void*,unsigned char*,unsigned);
ft_u32 native_runtime_memset(ft_u32,unsigned,unsigned);
int native_fs_findnext_core(struct ffblk*);
int native_fs_findnext_checked(struct ffblk*);
int native_fs_findnext(struct ffblk*);
int native_fs_findclose_core(struct ffblk*);
int native_fs_findclose(struct ffblk*);
#endif
