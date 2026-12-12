/* SPDX-License-Identifier: Apache-2.0
 * 02078180..0207823E: four 522-byte cwd buffers and root resets.
 */
#include "fs_path_abi.h"
int native_fs_paths_reset_all(void);
FN(native_fs_paths_initialize)
int native_fs_paths_initialize(void)
{
    fs_addr storage=native_runtime_malloc(2088);
    if(!storage){native_fs_path_errno=1;return -1;}
    for(unsigned drive=0;drive<4;++drive)native_fs_cwd_slots[drive]=storage+522*drive;
    native_fs_current_drive=0;
    native_fs_paths_reset_all();return 0;
}
FN(native_fs_paths_reset_all)
int native_fs_paths_reset_all(void)
{
    for(unsigned drive=0;drive<4;++drive){
        if(!native_fs_cwd_slots[drive])return -1;
        BYTE(native_fs_cwd_slots[drive])='\\';
        BYTE(native_fs_cwd_slots[drive]+1)=0;
    }
    return 0;
}
FN(native_fs_paths_reset_drive)
int native_fs_paths_reset_drive(int drive)
{
    if(!native_fs_cwd_slots[(unsigned)drive])return -1;
    BYTE(native_fs_cwd_slots[(unsigned)drive])='\\';
    BYTE(native_fs_cwd_slots[(unsigned)drive]+1)=0;return 0;
}
