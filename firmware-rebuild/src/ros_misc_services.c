/* SPDX-License-Identifier: Apache-2.0
 * Remaining ROS state/semaphore queries and interrupt wakeup forwarding.
 * All query policy is C; only the PSR/RETI service ABI uses assembly.
 */
#include "native_ros_sync.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))
typedef struct { unsigned waiting_task,count; } ros_sem_reference;
extern volatile native_ros_semaphore *const native_ros_semaphore_reference_root;
extern volatile native_ros_sync_task native_ros_first_task;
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
    if(id>8)return -52;
    volatile native_ros_semaphore *sem=native_ros_semaphore_reference_root+id;
    native_ros_link *node=sem->wait.next;
    unsigned task_id=0;
    if(node!=(native_ros_link *)sem){
        unsigned delta=(native_addr32)node-(native_addr32)&native_ros_first_task;
        task_id=((int)(delta*0x38e38e39u)>>3)+1;
    }
    /* This store precedes the count read in the factory, including aliases. */
    output->waiting_task=task_id;output->count=sem->count;return 0;
}
FN(native_ros_ref_sem) __attribute__((naked))
int native_ros_ref_sem(volatile ros_sem_reference *output,int id)
{
    __asm__ volatile("ld.w %r4, %psr\nsub %sp, 1\nld.w [%sp+0], %r4\n"
        "ext 3\nand %r4, -1\next 28\nor %r4, 0\nld.w %psr, %r4\n"
        "call native_ros_ref_sem_body\nreti\n");
}
FN(native_ros_iwup_tsk)
int native_ros_iwup_tsk(int id){return native_ros_wup_tsk(id);}
