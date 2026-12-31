/* SPDX-License-Identifier: Apache-2.0
 * Factory task creation, initial frames, exit/termination and first dispatch.
 * All task setup and initial dispatch calls are C. The compiler intrinsic
 * captures entry SP for the IRQ stack. Services still require PSR/RETI.
 */
#include "native_ros_task_contract.h"
#include "native_boot_state.h"
#include "native_ros_irq.h"
#define FN(n) __attribute__((section(".c_" #n)))
#include "native_ros_service.h"
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))

FN(native_ros_vcre_tsk)
int native_ros_vcre_tsk(int id,native_addr32 entry_pc,int priority,unsigned stack_top)
{
    if(id<=0)return ROS_E_ID;
    if(id>ROS_TASK_LIMIT)return ROS_E_NOEXS;
    unsigned index=(unsigned)priority-ROS_FIRST_PRIORITY;
    if(index>=ROS_PRIORITY_COUNT)return ROS_E_PAR;
    volatile native_ros_sync_task *task=native_ros_create_task_root+id;
    /* A null entry is accepted here. sta_tsk rejects it on start. */
    task->entry=entry_pc;
    task->initial_priority=(native_u8)index;
    task->stack_top=stack_top;task->state=ROS_TASK_DORMANT;task->epoch=0;task->deadline=0;
    native_ros_link_init(&task->ready_or_wait);
    native_ros_link_init(&task->timer);
    return 0;
}
BODY(native_ros_sta_tsk)
int native_ros_sta_tsk_body(int id,int start_code)
{
    (void)start_code; /* The factory does not place it in the initial frame. */
    if(id>ROS_TASK_LIMIT)return ROS_E_NOEXS;
    if(id<=0)return ROS_E_ID;
    volatile native_ros_sync_task *task=native_ros_start_task_root+id;
    if(!task->entry)return ROS_E_NOEXS;
    if(!(task->state&ROS_TASK_DORMANT))return ROS_E_OBJ;
    task->priority=task->initial_priority;task->wake_count=0;task->context_flags=ROS_FULL_CONTEXT;
    volatile NativeTaskInitialFrame *frame=(void*)(task->stack_top-sizeof(NativeTaskInitialFrame));
    task->saved_sp=(native_addr32)frame;
    frame->pc=task->entry;
    frame->psr=C33_PSR_IE;
    task->wait_flags=0;
    /* The two accumulator words (AHR/ALR) are intentionally left as the factory left them. */
    for(unsigned i=0;i<ROS_ELEMENT_COUNT(frame->registers);++i)frame->registers[i]=0;
    task->state=ROS_TASK_READY;native_ros_current_task=task;
    native_ros_queue_move((native_ros_link*)&native_ros_ready_queues[task->priority],(native_ros_link*)&task->ready_or_wait);
    native_ros_schedule();return 0;
}
BODY(native_ros_ext_tsk)
int native_ros_ext_tsk_body(void)
{
    native_ros_current_task->state|=ROS_TASK_DORMANT;
    native_ros_queue_remove((native_ros_link*)&native_ros_current_task->ready_or_wait);
    return native_ros_schedule();
}
BODY(native_ros_ter_tsk)
int native_ros_ter_tsk_body(int id)
{
    if(id<=0)return ROS_E_ID;
    if(id>ROS_TASK_LIMIT)return ROS_E_NOEXS;
    volatile native_ros_sync_task *task=native_ros_terminate_task_root+id;
    if(!task->entry)return ROS_E_NOEXS;
    if(task==native_ros_current_task || (task->state&ROS_TASK_DORMANT))return ROS_E_OBJ;
    task->state|=ROS_TASK_DORMANT;
    native_ros_queue_remove((native_ros_link*)&task->ready_or_wait);task->wait_flags=0;
    native_ros_queue_remove((native_ros_link*)&task->timer);
    return 0;
}
BODY(native_ros_sys_sta)
void native_ros_sys_sta_body(native_addr32 irq_stack_top)
{
    native_ros_irq_stack=irq_stack_top;
    native_ros_status&=~ROS_CPU_LOCKED;
}
ROS_SERVICE(native_ros_sta_tsk,(id,start_code),int id,int start_code)
ROS_EXIT_SERVICE(native_ros_ext_tsk)
ROS_SERVICE(native_ros_ter_tsk,(id),int id)
extern int native_ros_schedule_select(void);

/* The C33 target lowers this intrinsic to a single read of SP. Check
 * that this function has no prologue and that both CALL PCs remain on
 * the original stack. A tail jump would change the dispatcher frame. */
__attribute__((noinline,disable_tail_calls,section(".c_native_ros_sys_sta")))
void native_ros_sys_sta(void)
{
    native_ros_sys_sta_body((native_addr32)__builtin_stack_address());
    (void)native_ros_schedule_select();
}
