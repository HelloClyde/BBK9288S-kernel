/* SPDX-License-Identifier: Apache-2.0 */
#include "native_fs_spare.h"
#include "native_fs_physical_state.h"
#include "native_fs_block_maps.h"
#include "native_fs_block_dispatch.h"
#include "native_fs_nand_operations.h"

/* Explicitly preserve the same spare-page callbacks selected by physical
 * initialisation. No direct data writes, block allocation or retry policy. */
BLOCK_FN(native_fs_ClearSpareByte2)
int native_fs_ClearSpareByte2(unsigned drive,unsigned sector,unsigned count)
{
    native_fs_spare spare;
    (void)drive;
    if(!FS_SLOT(geometry).family||!count)return 0;
    if(!FS_SLOT(storage_busy))(void)native_ros_twai_sem(ROS_SEM_BLOCK_IO,ROS_SEM_WAIT_FOREVER);
    int result=0;
    do{
        unsigned shift=FS_SLOT(geometry).sector_shift_low&31u;
        unsigned index=sector>>shift;
        native_fs_block_map table=(native_fs_block_map)native_boot_ram_storage.logical_map;
        unsigned block=FS_MAP_ENTRY(table,index);
        if(block){
            unsigned physical=(block<<shift)+(sector&(FS_SLOT(geometry).sectors_per_block-1u));
            if(FS_SLOT(ops).read_spare(physical,spare.raw))result=-1;
            else{
                spare.byte2=0;
                if(FS_SLOT(ops).program_spare(physical,spare.raw))result=-1;
            }
        }
        ++sector;
    }while(--count);
    if(!FS_SLOT(storage_busy))(void)native_ros_sig_sem(ROS_SEM_BLOCK_IO);
    return result;
}
