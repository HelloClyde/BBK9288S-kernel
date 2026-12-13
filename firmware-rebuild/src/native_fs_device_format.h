/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_FS_DEVICE_FORMAT_RECOVERY_H
#define NATIVE_FS_DEVICE_FORMAT_RECOVERY_H
#include "fs_volume_abi.h"
#include "native_fs_physical_init.h"

typedef struct native_fs_device_format_frame {
    unsigned data[128];
    unsigned char zero_spare[16];
    ft_progress_callback callback;
    unsigned block_count,reported;
    int block_status;
} native_fs_device_format_frame;
_Static_assert(sizeof(native_fs_device_format_frame)==544 &&
 __builtin_offsetof(native_fs_device_format_frame,zero_spare)==512 &&
 __builtin_offsetof(native_fs_device_format_frame,callback)==528 &&
 __builtin_offsetof(native_fs_device_format_frame,block_count)==532 &&
 __builtin_offsetof(native_fs_device_format_frame,reported)==536 &&
 __builtin_offsetof(native_fs_device_format_frame,block_status)==540,
 "original local544; callback and data are distinct live objects");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_fs_device_format),
 int (*)(ft_progress_callback)),"actual private format callback ABI");
unsigned native_runtime_signed_divide(unsigned,unsigned);
int native_fs_device_format(ft_progress_callback);
#endif
