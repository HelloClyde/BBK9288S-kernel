/* SPDX-License-Identifier: Apache-2.0
 * Remaining ROS state/semaphore queries and interrupt wakeup forwarding.
 * All query policy is C; only the PSR/RETI service ABI uses assembly.
 */
#include "native_ros_registry.h"
#include "native_ros_task_number.h"
#include "native_ros_service.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))
int native_ros_wup_tsk(int);

FN(native_ros_ref_sys)
int native_ros_ref_sys(volatile unsigned *state)
{
    *state=native_ros_status;return 0;
}
BODY(native_ros_ref_sem)
int native_ros_ref_sem_body(volatile ros_sem_reference *output,int id)
{
    if(id<=0)return -35;
    if(id>ROS_SEM_LAST)return -52;
    volatile native_ros_semaphore *sem=native_ros_semaphore_reference_root+id;
    native_ros_link *node=sem->wait.next;
    unsigned task_id=0;
    if(node!=(native_ros_link *)sem)task_id=native_ros_task_number(node);
    /* This store precedes the count read in the factory, including aliases. */
    output->waiting_task=task_id;output->count=sem->count;return 0;
}
ROS_SERVICE(native_ros_ref_sem,(output,id),volatile ros_sem_reference *output,int id)
FN(native_ros_iwup_tsk)
int native_ros_iwup_tsk(int id){return native_ros_wup_tsk(id);}
