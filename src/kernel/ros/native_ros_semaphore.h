/* SPDX-License-Identifier: Apache-2.0
 * C33 ROS semaphore service ABI. IDs are one-based. Filesystem wrappers
 * take the filesystem semaphore even when a separate media transfer skips
 * its block lock. The heap has a third lock, used by malloc and free.
 */
#ifndef NATIVE_ROS_SEMAPHORE_H
#define NATIVE_ROS_SEMAPHORE_H
enum {
    ROS_SEM_FILESYSTEM = 1,
    ROS_SEM_BLOCK_IO = 2,
    ROS_SEM_HEAP = 4,
    ROS_SEM_LAST = 8,
    ROS_SEM_WAIT_FOREVER = -1,
    ROS_SEM_POLL = 0
};
typedef struct {
    unsigned waiting_task, count;
} ros_sem_reference;
int native_ros_twai_sem(int id, int timeout);
int native_ros_sig_sem(int id);
int native_ros_isig_sem(int id);
int native_ros_vchg_semcnt(int id, unsigned char count);
int native_ros_ref_sem(volatile ros_sem_reference *output, int id);
_Static_assert(sizeof(int)==4 && sizeof(void *)==4 && sizeof(ros_sem_reference)==8 &&
               __builtin_offsetof(ros_sem_reference,count)==4, "C33 semaphore ABI");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_ros_sig_sem),
                                            __typeof__(&native_ros_isig_sem)),
               "service and IRQ signal arguments");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_ros_twai_sem),
                                            int (*)(int,int)),
               "signed timeout for a blocking wait");
#endif
