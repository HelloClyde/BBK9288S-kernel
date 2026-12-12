/* SPDX-License-Identifier: Apache-2.0 */
#ifndef PRIVATE_FS_READ_QUERIES_ABI_H
#define PRIVATE_FS_READ_QUERIES_ABI_H
#include "fs_read_abi.h"
#ifndef _FSYSTEM_H_
struct diskfree_t {unsigned total_clusters,avail_clusters,sectors_per_cluster,bytes_per_sector;};
#endif
_Static_assert(sizeof(struct diskfree_t)==16 && offsetof(struct diskfree_t,avail_clusters)==4 && offsetof(struct diskfree_t,sectors_per_cluster)==8 && offsetof(struct diskfree_t,bytes_per_sector)==12,"SDK four32-bit diskfree fields");
extern ft_u32 native_runtime_strcpy(ft_u32,ft_u32);
extern ft_u32 native_runtime_strcat(ft_u32,ft_u32);
extern const volatile ft_u8 native_fs_count_wildcard[4],native_fs_count_slash_wildcard[5];
int native_fs_read_cluster(int,ft_u16,unsigned long,void*);
unsigned long native_fs_abs_read(void*,unsigned long,unsigned long,struct u_FAT_FILE*);
int native_fs_get_free(unsigned char,struct diskfree_t*);
int native_fs_getfn(const char*,unsigned long*);
#endif
