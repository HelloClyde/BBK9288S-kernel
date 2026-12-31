/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_ROS_REGISTRY_H
#define NATIVE_ROS_REGISTRY_H
#include "native_ros_objects.h"

/* Services index IDs 1..8. Several services use the same bank through
 * distinct constant slots. The clock occupies the eighth four-byte slot. */
#define NATIVE_ROS_REGISTRY(ROOT,CLOCK) \
    ROOT(flag_set,init_records20) \
    ROOT(flag_clear,init_records20) \
    ROOT(flag_wait,init_records20) \
    ROOT(flag_reference,init_records20) \
    ROOT(mail_send,init_records12) \
    ROOT(mail_receive,init_records12) \
    ROOT(mail_reference,init_records12) \
    CLOCK() \
    ROOT(create_task,first_task) \
    ROOT(create_mbf,init_records40) \
    ROOT(create_mpl,init_pool_a) \
    ROOT(create_mpf,init_pool_b) \
    ROOT(semaphore_signal,semaphores) \
    ROOT(semaphore_wait,semaphores) \
    ROOT(semaphore_reference,semaphores) \
    ROOT(define_cyclic,init_cyclic) \
    ROOT(activate_cyclic,init_cyclic) \
    ROOT(define_alarm,init_alarm) \
    ROOT(query_cyclic,init_cyclic) \
    ROOT(query_alarm,init_alarm) \
    ROOT(start_task,first_task) \
    ROOT(terminate_task,first_task) \
    ROOT(priority,first_task) \
    ROOT(release_wait,first_task) \
    ROOT(query_task,first_task) \
    ROOT(suspend,first_task) \
    ROOT(resume,first_task) \
    ROOT(wakeup,first_task) \
    ROOT(cancel_wakeup,first_task) \
    ROOT(send_mbf,init_records40) \
    ROOT(receive_mbf,init_records40) \
    ROOT(query_mbf,init_records40) \
    ROOT(get_mpl,init_pool_a) \
    ROOT(release_mpl,init_pool_a) \
    ROOT(get_mpf,init_pool_b) \
    ROOT(release_mpf,init_pool_b) \
    ROOT(ref_mpl,init_pool_a) \
    ROOT(ref_mpf,init_pool_b)
#define DECLARE_ROOT(name,bank) \
    extern __typeof__(native_ros_##bank[0]) *const native_ros_##name##_root;
#define DECLARE_TICK() extern const volatile native_u16 native_ros_tick_step;
NATIVE_ROS_REGISTRY(DECLARE_ROOT,DECLARE_TICK)
#undef DECLARE_TICK
#undef DECLARE_ROOT
#endif
