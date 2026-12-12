/* SPDX-License-Identifier: Apache-2.0
 * Factory task creation, initial frames, exit/termination and first dispatch.
 * All state/frame construction is C. Only service PSR/RETI and capture of the
 * entry SP for the shared IRQ stack require CPU boundary assembly.
 */
#include "native_ros_irq.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))
#define SERVICE(t,n,...) \
 __attribute__((section(".c_" #n),naked)) t n(__VA_ARGS__) { \
 __asm__ volatile("ld.w %r4, %psr\nsub %sp, 1\nld.w [%sp+0], %r4\n" \
 "ext 3\nand %r4, -1\next 28\nor %r4, 0\nld.w %psr, %r4\ncall " #n "_body\nreti\n"); }
extern volatile native_ros_sync_task *const native_ros_create_task_root;
extern volatile native_ros_sync_task *const native_ros_start_task_root;
extern volatile native_ros_sync_task *const native_ros_terminate_task_root;

FN(native_ros_vcre_tsk)
int native_ros_vcre_tsk(int id,void (*entry)(int),int priority,unsigned stack_top)
{
    if(id<=0)return -35;
    if(id>8)return -52;
    unsigned index=(unsigned)priority-1;
    if(index>7)return -33;
    volatile native_ros_sync_task *task=native_ros_create_task_root+id;
    task->entry=(native_addr32)entry;task->initial_priority=(native_u8)index;
    task->stack_top=stack_top;task->state=16;task->epoch=0;task->deadline=0;
    task->ready_or_wait.next=(native_ros_link*)task;
    task->ready_or_wait.previous=(native_ros_link*)task;
    task->timer.next=(native_ros_link*)&task->timer;
    task->timer.previous=(native_ros_link*)&task->timer;
    return 0;
}
BODY(native_ros_sta_tsk)
int native_ros_sta_tsk_body(int id,int start_code)
{
    (void)start_code; /* The factory does not place it in the initial frame. */
    if(id>8)return -52;
    if(id<=0)return -35;
    volatile native_ros_sync_task *task=native_ros_start_task_root+id;
    if(!task->entry)return -52;
    if(!(task->state&16))return -63;
    task->priority=task->initial_priority;task->wake_count=0;task->context_flags=1;
    volatile native_u32 *frame=(void*)(task->stack_top-80);
    task->saved_sp=(native_addr32)frame;
    frame[19]=task->entry;frame[18]=16;task->wait_flags=0;
    /* Frame[0..1] (AHR/ALR) are intentionally left as the factory left them. */
    for(unsigned i=0;i<16;++i)frame[2+i]=0;
    task->state=3;native_ros_current_task=task;
    native_ros_queue_move((native_ros_link*)&native_ros_ready_queues[task->priority],(native_ros_link*)task);
    native_ros_schedule();return 0;
}
BODY(native_ros_ext_tsk)
int native_ros_ext_tsk_body(void)
{
    native_ros_current_task->state|=16;
    native_ros_queue_remove((native_ros_link*)native_ros_current_task);
    return native_ros_schedule();
}
BODY(native_ros_ter_tsk)
int native_ros_ter_tsk_body(int id)
{
    if(id<=0)return -35;
    if(id>8)return -52;
    volatile native_ros_sync_task *task=native_ros_terminate_task_root+id;
    if(!task->entry)return -52;
    if(task==native_ros_current_task || (task->state&16))return -63;
    task->state|=16;
    native_ros_queue_remove((native_ros_link*)task);task->wait_flags=0;
    native_ros_queue_remove((native_ros_link*)&task->timer);
    return 0;
}
BODY(native_ros_sys_sta)
void native_ros_sys_sta_body(native_addr32 irq_stack_top)
{
    native_ros_irq_stack=irq_stack_top;
    native_ros_status&=~3u;
}
SERVICE(int,native_ros_sta_tsk,int id,int start_code)
SERVICE(void,native_ros_ext_tsk,void)
SERVICE(int,native_ros_ter_tsk,int id)
__attribute__((section(".c_native_ros_sys_sta"),naked))
void native_ros_sys_sta(void)
{
    __asm__ volatile("ld.w %r6, %sp\ncall native_ros_sys_sta_body\n"
        "call native_ros_schedule_select\nret\n");
}
