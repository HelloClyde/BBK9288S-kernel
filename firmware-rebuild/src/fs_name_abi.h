/* SPDX-License-Identifier: Apache-2.0 - directory-name service ABI. */
#ifndef PRIVATE_FS_NAME_ABI_H
#define PRIVATE_FS_NAME_ABI_H
#include <stddef.h>
typedef unsigned fn_u32;
typedef unsigned short fn_u16;
typedef unsigned char fn_u8;
typedef struct {fn_u32 last,first,offset,bytes;} fn_range;
_Static_assert(sizeof(void*)==4 && sizeof(fn_u32)==4 && sizeof(fn_u16)==2,"C33 scalar ABI");
_Static_assert(sizeof(fn_range)==16 && offsetof(fn_range,first)==4 &&
    offsetof(fn_range,offset)==8 && offsetof(fn_range,bytes)==12,"native NLS range records");
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define B(p) (*(const volatile fn_u8*)(p))
#define OUT(p) (*(volatile fn_u8*)(p))
extern const fn_u32 native_fs_nls_oem_count,native_fs_nls_ucs_count;
extern const fn_range native_fs_nls_oem_ranges[],native_fs_nls_ucs_ranges[];
extern const fn_u16 native_fs_nls_oem_data[],native_fs_nls_ucs_data[];
unsigned native_fs_name_ascii_equal(unsigned,unsigned);
unsigned native_fs_name_match(const fn_u8*,const void*,unsigned);
void native_fs_short_name_to_text(const fn_u8*,fn_u8*);
void native_fs_name_to_oem(const void*,fn_u8*,unsigned);
unsigned native_fs_oem_to_ucs(unsigned);
unsigned native_fs_ucs_to_oem(unsigned);
void native_fs_oem_pair(unsigned,unsigned,fn_u8*,fn_u8*);
unsigned native_fs_oem_pair_high(unsigned,unsigned);
unsigned native_fs_oem_pair_low(unsigned,unsigned);
void native_fs_ucs_pair(unsigned,unsigned,fn_u8*,fn_u8*);
unsigned native_fs_ucs_pair_first(unsigned,unsigned);
unsigned native_fs_ucs_pair_second(unsigned,unsigned);
#endif
