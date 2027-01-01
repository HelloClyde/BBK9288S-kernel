/* SPDX-License-Identifier: Apache-2.0 - iterator continuation/close contracts. */
#ifndef PRIVATE_FS_ENUMERATION_ABI_H
#define PRIVATE_FS_ENUMERATION_ABI_H
#include "native_ros_semaphore.h"
#include "native_fs_name_calls.h"
#include "fs_traversal_abi.h"
#ifndef _FSYSTEM_H_
struct ffblk {long ff_reserved,ff_fsize;unsigned long ff_attrib;unsigned short ff_ftime,ff_fdate;short ff_drive;unsigned char ff_name[520];int ff_StartLump;};
#endif
/* FindFirst and subdirectory continuation store a word in this
 * slot. The next scan tests the low halfword for the root directory. */
typedef struct {
    short drive;
    ft_u8 attributes, reserved;
    int index;
    union {
        ft_u32 cluster_word;
        struct { ft_u16 cluster, padding; };
    };
    ft_u8 pattern[];
} ft_directory_iterator;
enum {
    FS_ITERATOR_PATTERN_BYTES = 256,
    FS_ITERATOR_BYTES = offsetof(ft_directory_iterator,pattern) + FS_ITERATOR_PATTERN_BYTES
};
_Static_assert(offsetof(ft_directory_iterator,cluster_word)==8 &&
               offsetof(ft_directory_iterator,padding)==10 && FS_ITERATOR_BYTES==268,
               "iterator cluster word and trailing allocation");
_Static_assert(sizeof(struct ffblk)==544 && offsetof(struct ffblk,ff_name)==18 && offsetof(struct ffblk,ff_StartLump)==540,"SDK full ffblk");
_Static_assert(sizeof(ft_directory_iterator)==12 && offsetof(ft_directory_iterator,index)==4 && offsetof(ft_directory_iterator,cluster)==8 && offsetof(ft_directory_iterator,pattern)==12,"native iterator prefix; actual First allocates268 bytes");
#include "native_boot_io.h"
extern volatile ft_u32 native_fs_first_root_sector;
extern volatile ft_u16 native_fs_root_sectors;
#include "native_runtime_bytes.h"
int native_fs_findnext_core(struct ffblk*);
int native_fs_findnext_checked(struct ffblk*);
int native_fs_findnext(struct ffblk*);
int native_fs_findclose_core(struct ffblk*);
int native_fs_findclose(struct ffblk*);
#endif
