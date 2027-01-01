/* SPDX-License-Identifier: Apache-2.0
 * Factory task control. All policy and state changes are C; service veneers
 * implement only the established PSR/RETI CPU calling convention.
 */
#include "native_ros_task_contract.h"
#include "native_ros_task_number.h"
#include "native_ros_service.h"
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))

BODY(native_ros_dis_dsp)
int native_ros_dis_dsp_body(void)
{
    if(native_cpu_lock_depth || native_ros_status==ROS_CPU_LOCKED)return ROS_E_CTX;
    native_ros_status|=ROS_DISPATCH_DISABLED;return 0;
}
BODY(native_ros_ena_dsp)
int native_ros_ena_dsp_body(void)
{
    if(native_cpu_lock_depth || native_ros_status==ROS_CPU_LOCKED)return ROS_E_CTX;
    native_ros_status&=~ROS_DISPATCH_DISABLED;
    if(native_ros_pending&ROS_RESCHEDULE)native_ros_schedule();
    return 0;
}
BODY(native_ros_chg_pri)
int native_ros_chg_pri_body(int id,int priority)
{
    if(id<0 || (!id && native_cpu_lock_depth))return ROS_E_ID;
    if(id>ROS_TASK_LIMIT)return ROS_E_NOEXS;
    unsigned index=(unsigned)priority-ROS_FIRST_PRIORITY;
    if(index>=ROS_PRIORITY_COUNT)return ROS_E_PAR;
    volatile native_ros_sync_task *task=id?native_ros_priority_root+id:native_ros_current_task;
    if(!task->entry)return ROS_E_NOEXS;
    if(task->state&ROS_TASK_DORMANT)return ROS_E_OBJ;
    task->priority=(signed char)index;
    if(task->state&~ROS_TASK_READY)return 0;
    native_ros_queue_move((native_ros_link*)&native_ros_ready_queues[index],(native_ros_link*)&task->ready_or_wait);
    native_ros_schedule();return 0;
}
BODY(native_ros_rot_rdq)
int native_ros_rot_rdq_body(int priority)
{
    if((unsigned)priority>ROS_PRIORITY_COUNT)return ROS_E_PAR;
    int index=priority?priority-ROS_FIRST_PRIORITY:native_ros_current_task->priority;
    volatile native_ros_link *head=&native_ros_ready_queues[index];
    native_ros_queue_move((native_ros_link*)head,head->next);
    native_ros_schedule();return 0;
}
BODY(native_ros_rel_wai)
int native_ros_rel_wai_body(int id)
{
    if(id<=0)return ROS_E_ID;
    if(id>ROS_TASK_LIMIT)return ROS_E_NOEXS;
    volatile native_ros_sync_task *task=native_ros_release_wait_root+id;
    if(!task->entry)return ROS_E_NOEXS;
    if(task==native_ros_current_task || (task->state&ROS_TASK_DORMANT) || !(task->state&~ROS_TASK_READY))return ROS_E_OBJ;
    task->state&=~ROS_TASK_WAITING;task->wait_flags=0;
    if(!task->context_flags)native_ros_write_wait_result(task,(unsigned)ROS_E_RLWAI);
    native_ros_queue_remove((native_ros_link*)&task->timer);
    native_ros_queue_move((native_ros_link*)&native_ros_ready_queues[task->priority],(native_ros_link*)&task->ready_or_wait);
    native_ros_schedule();return 0;
}
BODY(native_ros_get_tid)
int native_ros_get_tid_body(volatile int *output)
{
    /* The factory's interrupt-side zero store falls through; keep both
     * volatile stores, including the case where output aliases current. */
    if(native_cpu_lock_depth)*output=0;
    *output=(int)native_ros_task_number(native_ros_current_task);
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
    native_ros_queue_remove((native_ros_link*)&native_ros_current_task->ready_or_wait);
    return native_ros_schedule();
}
typedef struct { int priority; unsigned state; } native_ros_task_query_output;
_Static_assert(sizeof(native_ros_task_query_output)==8,"native task query ABI");
BODY(native_ros_task_query)
int native_ros_task_query_body(volatile native_ros_task_query_output *output,int id)
{
    if(id<0 || (!id && native_cpu_lock_depth))return ROS_E_ID;
    if(id>ROS_TASK_LIMIT)return ROS_E_NOEXS;
    volatile native_ros_sync_task *task=id?native_ros_query_task_root+id:native_ros_current_task;
    if(!task->entry)return ROS_E_NOEXS;
    output->priority=task->priority+ROS_FIRST_PRIORITY;
    output->state=task->state;
    return 0;
}
BODY(native_ros_sus_tsk)
int native_ros_sus_tsk_body(int id)
{
    if(id<=0)return ROS_E_ID;
    if(id>ROS_TASK_LIMIT)return ROS_E_NOEXS;
    volatile native_ros_sync_task *task=native_ros_suspend_root+id;
    if(!task->entry)return ROS_E_NOEXS;
    if(task==native_ros_current_task || (task->state&ROS_TASK_DORMANT))return ROS_E_OBJ;
    unsigned state=task->state;
    if(state&ROS_TASK_SUSPENDED)return ROS_E_QOVR;
    task->state=state|ROS_TASK_SUSPENDED;return 0;
}
BODY(native_ros_rsm_tsk)
int native_ros_rsm_tsk_body(int id)
{
    if(id<=0)return ROS_E_ID;
    if(id>ROS_TASK_LIMIT)return ROS_E_NOEXS;
    volatile native_ros_sync_task *task=native_ros_resume_root+id;
    if(!task->entry)return ROS_E_NOEXS;
    if(task==native_ros_current_task || (task->priority_and_state&ROS_PACK_STATE(ROS_TASK_DORMANT | ROS_TASK_SUSPENDED))!=ROS_PACK_STATE(ROS_TASK_SUSPENDED))return ROS_E_OBJ;
    task->state&=~ROS_TASK_SUSPENDED;
    native_ros_schedule();return 0;
}
ROS_SERVICE(native_ros_dis_dsp,(),void)
ROS_SERVICE(native_ros_ena_dsp,(),void)
ROS_SERVICE(native_ros_chg_pri,(id,priority),int id,int priority)
ROS_SERVICE(native_ros_rot_rdq,(priority),int priority)
ROS_SERVICE(native_ros_rel_wai,(id),int id)
ROS_SERVICE(native_ros_get_tid,(output),volatile int *output)
ROS_SERVICE(native_ros_task_clear_current,(),void)
ROS_SERVICE(native_ros_task_query,(output,id),volatile native_ros_task_query_output *output,int id)
ROS_SERVICE(native_ros_sus_tsk,(id),int id)
ROS_SERVICE(native_ros_rsm_tsk,(id),int id)
