/* SPDX-License-Identifier: Apache-2.0 - private original FindFirst/search ABI. */
#ifndef PRIVATE_FS_FIRST_ABI_H
#define PRIVATE_FS_FIRST_ABI_H
#include "native_fs_path_calls.h"
#include "native_fs_name_calls.h"
#include "fs_enumeration_abi.h"
#include "native_fs_directory_records.h"

/* A cached short entry lives at an aligned offset in an open handle.
 * Keep the raw bytes for directory copies. This typed view is only for
 * the cached entry. On-disk fragments still use byte offsets. */
typedef struct {
    ft_u8 stem[8], extension[3], attributes, reserved, create_fraction;
    ft_u16 create_time, create_date, access_date, upper_cluster;
    ft_u16 write_time, write_date, first_cluster;
    ft_u32 file_size;
} ft_open_entry;
#define FS_CHECK_CACHED_FIELD(field) \
    _Static_assert(offsetof(ft_open_entry,field)==FS_SHORT(field) && \
                   sizeof(((ft_open_entry *)0)->field)==sizeof(((NativeFatEntry *)0)->field), \
                   "FAT cached field: " #field)
FS_CHECK_CACHED_FIELD(stem);
FS_CHECK_CACHED_FIELD(extension);
FS_CHECK_CACHED_FIELD(attributes);
FS_CHECK_CACHED_FIELD(reserved);
FS_CHECK_CACHED_FIELD(create_fraction);
FS_CHECK_CACHED_FIELD(create_time);
FS_CHECK_CACHED_FIELD(create_date);
FS_CHECK_CACHED_FIELD(access_date);
FS_CHECK_CACHED_FIELD(upper_cluster);
FS_CHECK_CACHED_FIELD(write_time);
FS_CHECK_CACHED_FIELD(write_date);
FS_CHECK_CACHED_FIELD(first_cluster);
FS_CHECK_CACHED_FIELD(file_size);
#undef FS_CHECK_CACHED_FIELD

/* Directory creation reuses the low byte of last_cluster as a slot
 * count. Seek reads the low half of the word used for current_cluster.
 * The unsigned views retain the original arithmetic of the raw loads. */
typedef struct {
    short device;
    ft_u16 alignment;
    union { ft_u8 entry[FS_ENTRY_BYTES]; ft_open_entry record; };
    ft_u32 buffer, root_sector;
    ft_u16 nth_entry, subdirectory_cluster, nth_in_cluster;
    union { ft_u16 last_cluster; ft_u8 lfn_run; };
    int handle;
    union { int position; ft_u32 position_bits; };
    union { short drive; ft_u16 drive_bits; };
    ft_u16 flags;
    int owner;
    ft_u32 cluster_list;
    union { ft_u32 current_cluster; ft_u16 cluster_low; };
    union { int empty; ft_u32 empty_bits; };
} ft_fat_file;

#define FS_FILE_VIEW(ptr) (*(volatile ft_fat_file *)(ptr))
/* A few call sites must carry an integer address through intervening
 * calls. Derive the lane type and displacement from the same member.
 * Forming a C pointer too early changes C33 stack usage and reloads. */
#define FS_FILE_LANE(ptr,member) \
    (*(volatile __typeof__(((ft_fat_file *)0)->member) *) \
      ((ft_u32)(ptr)+offsetof(ft_fat_file,member)))
_Static_assert(__BYTE_ORDER__==__ORDER_LITTLE_ENDIAN__, "C33 low lanes");
_Static_assert(sizeof(ft_open_entry)==FS_ENTRY_BYTES && _Alignof(ft_fat_file)==4 &&
               offsetof(ft_fat_file,record)==4 &&
               offsetof(ft_fat_file,record.first_cluster)==30 &&
               offsetof(ft_fat_file,record.file_size)==32,"cached FAT directory view");
_Static_assert(offsetof(ft_fat_file,lfn_run)==50 &&
               offsetof(ft_fat_file,position_bits)==56 && offsetof(ft_fat_file,drive_bits)==60 &&
               offsetof(ft_fat_file,cluster_low)==72 && offsetof(ft_fat_file,empty_bits)==76,
               "file stream widths and overlapping fields");
_Static_assert(sizeof(ft_fat_file)==80 && offsetof(ft_fat_file,entry)==4 && offsetof(ft_fat_file,buffer)==36 && offsetof(ft_fat_file,root_sector)==40 && offsetof(ft_fat_file,handle)==52 && offsetof(ft_fat_file,drive)==60 && offsetof(ft_fat_file,owner)==64,"actual80-byte native/SDK FAT file layout");
extern volatile signed char native_fs_drive_count;
extern volatile ft_u32 native_fs_file_table[100];
#include "native_runtime_bytes.h"
unsigned native_fs_parse_drive(ft_u32,short*);
unsigned native_fs_name_needs_lfn(ft_u32);
unsigned native_fs_split_short_name(ft_u32,ft_u32,ft_u32);
unsigned native_fs_name_unit_count(ft_u32);
unsigned native_fs_uppercase_oem(ft_u32);
int native_fs_find_free_file_slot(void);
ft_u32 native_fs_match_component(int,int,volatile ft_lfn_cursor*,ft_u32,ft_u32);
int native_fs_find_directory(ft_fat_file*,ft_u32,volatile ft_lfn_cursor*,int);
int native_fs_findfirst_core(const char*,struct ffblk*,unsigned);
int native_fs_findfirst_checked(const char*,struct ffblk*,unsigned);
int native_fs_findfirst(const char*,unsigned,struct ffblk*);
#endif
