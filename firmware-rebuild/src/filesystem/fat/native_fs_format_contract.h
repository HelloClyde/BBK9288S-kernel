/* SPDX-License-Identifier: Apache-2.0
 * FS slot 23. The boot task and the format window supply different
 * progress functions. BDA callers may pass their own function or null.
 * The legacy label value (const char *)1 suppresses both arguments.
 */
#ifndef NATIVE_FS_FORMAT_CONTRACT_H
#define NATIVE_FS_FORMAT_CONTRACT_H
typedef int (*ft_progress_callback)(int);
int native_fs_format(const char *label,ft_progress_callback progress);
_Static_assert(sizeof(ft_progress_callback)==4 && sizeof(int)==4,
               "C33 FS progress callback ABI");
#endif
