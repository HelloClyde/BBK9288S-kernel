/* SPDX-License-Identifier: Apache-2.0
 * File search and the volume initializer call the same path services.
 * The split routine passes native address words. Stat takes SDK pointers.
 */
#ifndef NATIVE_FS_PATH_CALLS_H
#define NATIVE_FS_PATH_CALLS_H
struct _stat;
typedef unsigned fs_addr;
_Static_assert(sizeof(fs_addr)==4 && sizeof(void *)==4,"C33 file address ABI");
int native_fs_path_split_drive(fs_addr input, fs_addr output);
int native_fs_paths_initialize(void);
int native_fs_stat(char *path, struct _stat *output);
#endif
