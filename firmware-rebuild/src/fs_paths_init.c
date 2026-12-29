/* SPDX-License-Identifier: Apache-2.0
 * 02078180..0207823E: four 522-byte cwd buffers and root resets.
 */
#include "native_fs_name_workspace.h"
#include "fs_path_abi.h"
enum {
    CWD_DRIVE_COUNT = sizeof(native_boot_ram_storage.cwd_slots) /
                      sizeof(native_boot_ram_storage.cwd_slots[0])
};
typedef NativeFatNameWorkspace NativeFatCwdBank[CWD_DRIVE_COUNT];
_Static_assert(CWD_DRIVE_COUNT==4 && sizeof(NativeFatCwdBank)==2088,
               "four independent FAT working directories");
int native_fs_paths_reset_all(void);
FN(native_fs_paths_initialize)
int native_fs_paths_initialize(void)
{
    fs_addr storage=native_runtime_malloc(sizeof(NativeFatCwdBank));
    if(!storage){native_fs_path_errno=1;return -1;}
    for(unsigned drive=0;drive<CWD_DRIVE_COUNT;++drive)native_boot_ram_storage.cwd_slots[drive]=storage+sizeof(NativeFatNameWorkspace)*drive;
    native_fs_current_drive=0;
    native_fs_paths_reset_all();return 0;
}
FN(native_fs_paths_reset_all)
int native_fs_paths_reset_all(void)
{
    for(unsigned drive=0;drive<CWD_DRIVE_COUNT;++drive){
        if(!native_boot_ram_storage.cwd_slots[drive])return -1;
        BYTE(native_boot_ram_storage.cwd_slots[drive])='\\';
        BYTE(native_boot_ram_storage.cwd_slots[drive]+1)=0;
    }
    return 0;
}
FN(native_fs_paths_reset_drive)
int native_fs_paths_reset_drive(int drive)
{
    if(!native_boot_ram_storage.cwd_slots[(unsigned)drive])return -1;
    BYTE(native_boot_ram_storage.cwd_slots[(unsigned)drive])='\\';
    BYTE(native_boot_ram_storage.cwd_slots[(unsigned)drive]+1)=0;return 0;
}

/* Original startup storage is copied to this address before use. */
__attribute__((used,aligned(4),section(".bss.native_boot_ram_storage")))
volatile struct StorageState native_boot_ram_storage;
