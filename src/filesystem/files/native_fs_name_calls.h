/* SPDX-License-Identifier: Apache-2.0
 * Both enumeration and the NLS providers use these entry points. Keep
 * patterns byte-oriented and converted names opaque until flags select
 * their encoding. Do not leak private NLS load/store macros to callers.
 */
#ifndef NATIVE_FS_NAME_CALLS_H
#define NATIVE_FS_NAME_CALLS_H
unsigned native_fs_name_ascii_equal(unsigned left, unsigned right);
unsigned native_fs_name_match(const unsigned char *pattern, const void *target,
                              unsigned flags);
void native_fs_short_name_to_text(const unsigned char *entry, unsigned char *output);
void native_fs_name_to_oem(const void *name, unsigned char *output, unsigned flags);
unsigned native_fs_oem_pair_high(unsigned first, unsigned second);
unsigned native_fs_oem_pair_low(unsigned first, unsigned second);
#endif
