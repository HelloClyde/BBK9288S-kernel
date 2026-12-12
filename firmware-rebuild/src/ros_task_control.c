/* SPDX-License-Identifier: Apache-2.0
 * Factory task control. All policy and state changes are C; service veneers
 * implement only the established PSR/RETI CPU calling convention.
 */
#include "native_ros_sync.h"
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))
#define SERVICE(n,...) \
 __attribute__((section(".c_" #n),naked)) int n(__VA_ARGS__) { \
 __asm__ volatile("ld.w %r4, %psr\nsub %sp, 1\nld.w [%sp+0], %r4\n" \
 "ext 3\nand %r4, -1\next 28\nor %r4, 0\nld.w %psr, %r4\ncall " #n "_body\nreti\n"); }
extern volatile native_u8 native_ros_pending;
extern volatile native_ros_sync_task *const native_ros_priority_root;
extern volatile native_ros_sync_task *const native_ros_release_wait_root;
extern volatile native_ros_sync_task *const native_ros_query_task_root;
extern volatile native_ros_sync_task *const native_ros_suspend_root;
extern volatile native_ros_sync_task *const native_ros_resume_root;
extern volatile native_ros_sync_task native_ros_first_task;

BODY(native_ros_dis_dsp)
int native_ros_dis_dsp_body(void)
{
    if(native_cpu_lock_depth || native_ros_status==3)return -69;
    native_ros_status|=1;return 0;
}
BODY(native_ros_ena_dsp)
int native_ros_ena_dsp_body(void)
{
    if(native_cpu_lock_depth || native_ros_status==3)return -69;
    native_ros_status&=~1u;
    if(native_ros_pending&1)native_ros_schedule();
    return 0;
}
BODY(native_ros_chg_pri)
int native_ros_chg_pri_body(int id,int priority)
{
    if(id<0 || (!id && native_cpu_lock_depth))return -35;
    if(id>8)return -52;
    unsigned index=(unsigned)priority-1;
    if(index>7)return -33;
    volatile native_ros_sync_task *task=id?native_ros_priority_root+id:native_ros_current_task;
    if(!task->entry)return -52;
    if(task->state&16)return -63;
    task->priority=(signed char)index;
    if(task->state&~3u)return 0;
    native_ros_queue_move((native_ros_link*)&native_ros_ready_queues[index],(native_ros_link*)task);
    native_ros_schedule();return 0;
}
BODY(native_ros_rot_rdq)
int native_ros_rot_rdq_body(int priority)
{
    if((unsigned)priority>8)return -33;
    int index=priority?priority-1:native_ros_current_task->priority;
    volatile native_ros_link *head=&native_ros_ready_queues[index];
    native_ros_queue_move((native_ros_link*)head,head->next);
    native_ros_schedule();return 0;
}
BODY(native_ros_rel_wai)
int native_ros_rel_wai_body(int id)
{
    if(id<=0)return -35;
    if(id>8)return -52;
    volatile native_ros_sync_task *task=native_ros_release_wait_root+id;
    if(!task->entry)return -52;
    if(task==native_ros_current_task || (task->state&16) || !(task->state&~3u))return -63;
    task->state&=~4u;task->wait_flags=0;
    if(!task->context_flags)*(volatile unsigned*)task->saved_sp=(unsigned)-86;
    native_ros_queue_remove((native_ros_link*)&task->timer);
    native_ros_queue_move((native_ros_link*)&native_ros_ready_queues[task->priority],(native_ros_link*)task);
    native_ros_schedule();return 0;
}
BODY(native_ros_get_tid)
int native_ros_get_tid_body(volatile int *output)
{
    /* The factory's interrupt-side zero store falls through; keep both
     * volatile stores, including the case where output aliases current. */
    if(native_cpu_lock_depth)*output=0;
    unsigned delta=(native_addr32)native_ros_current_task-(native_addr32)&native_ros_first_task;
    unsigned low_product=delta*0x38e38e39u;
    *output=((int)low_product>>3)+1;
    return 0;
}
BODY(native_ros_task_clear_current)
int native_ros_task_clear_current_body(void)
{
    volatile native_ros_sync_task *task=native_ros_current_task;
    task->entry=0;task->deadline=0;task->epoch=0;task->wake_count=0;task->priority=0;
    native_ros_current_task->initial_priority=0;
    native_ros_current_task->context_flags=0;
    native_ros_current_task->state=0;
    native_ros_current_task->wait_flags=0;
    native_ros_queue_remove((native_ros_link*)native_ros_current_task);
    return native_ros_schedule();
}
typedef struct { int priority; unsigned state; } native_ros_task_query_output;
_Static_assert(sizeof(native_ros_task_query_output)==8,"native task query ABI");
BODY(native_ros_task_query)
int native_ros_task_query_body(volatile native_ros_task_query_output *output,int id)
{
    if(id<0 || (!id && native_cpu_lock_depth))return -35;
    if(id>8)return -52;
    volatile native_ros_sync_task *task=id?native_ros_query_task_root+id:native_ros_current_task;
    if(!task->entry)return -52;
    output->priority=task->priority+1;
    output->state=task->state;
    return 0;
}
BODY(native_ros_sus_tsk)
int native_ros_sus_tsk_body(int id)
{
    if(id<=0)return -35;
    if(id>8)return -52;
    volatile native_ros_sync_task *task=native_ros_suspend_root+id;
    if(!task->entry)return -52;
    if(task==native_ros_current_task || (task->state&16))return -63;
    unsigned state=task->state;
    if(state&8)return -73;
    task->state=state|8;return 0;
}
BODY(native_ros_rsm_tsk)
int native_ros_rsm_tsk_body(int id)
{
    if(id<=0)return -35;
    if(id>8)return -52;
    volatile native_ros_sync_task *task=native_ros_resume_root+id;
    if(!task->entry)return -52;
    if(task==native_ros_current_task || (task->priority_and_state&0x18000000u)!=0x08000000u)return -63;
    task->state&=~8u;
    native_ros_schedule();return 0;
}
SERVICE(native_ros_dis_dsp,void)
SERVICE(native_ros_ena_dsp,void)
SERVICE(native_ros_chg_pri,int id,int priority)
SERVICE(native_ros_rot_rdq,int priority)
SERVICE(native_ros_rel_wai,int id)
SERVICE(native_ros_get_tid,volatile int *output)
SERVICE(native_ros_task_clear_current,void)
SERVICE(native_ros_task_query,volatile native_ros_task_query_output *output,int id)
SERVICE(native_ros_sus_tsk,int id)
SERVICE(native_ros_rsm_tsk,int id)
