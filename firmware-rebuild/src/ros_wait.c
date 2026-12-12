/* SPDX-License-Identifier: Apache-2.0
 * Factory time, delay, sleep and queued-wakeup semantics. Service entries
 * use the existing PSR/RETI CPU contract; the policy and state changes are C.
 */
#include "native_ros_sync.h"
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))
#define SERVICE(n,...) \
 __attribute__((section(".c_" #n),naked)) int n(__VA_ARGS__) { \
 __asm__ volatile("ld.w %r4, %psr\nsub %sp, 1\nld.w [%sp+0], %r4\n" \
 "ext 3\nand %r4, -1\next 28\nor %r4, 0\nld.w %psr, %r4\ncall " #n "_body\nreti\n"); }
typedef struct native_ros_time { native_u16 epoch,padding; native_u32 tick; } native_ros_time;
_Static_assert(sizeof(native_ros_time)==8 && offsetof(native_ros_time,tick)==4,"ROS SYSTIME ABI");
extern volatile native_ros_sync_task *const native_ros_wakeup_root;
extern volatile native_ros_sync_task *const native_ros_cancel_wakeup_root;

static __attribute__((always_inline)) inline void set_deadline(unsigned timeout)
{
    volatile native_ros_sync_task *task=native_ros_current_task;
    native_u16 epoch=native_ros_tick_epoch;task->epoch=epoch;
    unsigned now=native_ros_tick;
    if(now+timeout<now)task->epoch=(native_u16)(epoch+1);
    task=native_ros_current_task;task->deadline=native_ros_tick+timeout;
}
BODY(native_ros_set_tim)
int native_ros_set_tim_body(volatile native_ros_time *time)
{
    if((short)time->epoch<0)return -33;
    native_ros_tick_epoch=time->epoch;
    native_ros_tick=time->tick;
    return 0;
}
BODY(native_ros_get_tim)
int native_ros_get_tim_body(volatile native_ros_time *time)
{
    time->epoch=native_ros_tick_epoch;
    time->tick=native_ros_tick;
    return 0;
}
BODY(native_ros_dly_tsk)
int native_ros_dly_tsk_body(int delay)
{
    if(native_cpu_lock_depth || (native_ros_status&1))return -69;
    if(delay<=0)return -33;
    set_deadline((unsigned)delay);
    volatile native_ros_sync_task *task=native_ros_current_task;
    task->state|=4;task->wait_flags|=2;
    native_ros_queue_remove((native_ros_link*)native_ros_current_task);
    native_ros_timer_insert((native_ros_link*)&native_ros_current_task->timer);
    return native_ros_schedule();
}
BODY(native_ros_tslp_tsk)
int native_ros_tslp_tsk_body(int timeout)
{
    if(native_cpu_lock_depth || (native_ros_status&1))return -69;
    if(timeout<=-2)return -33;
    volatile native_ros_sync_task *task=native_ros_current_task;
    if(task->wake_count){task->wake_count-=1;return 0;}
    if(timeout==0)return -85;
    task->state|=4;task->wait_flags|=1;
    native_ros_queue_remove((native_ros_link*)native_ros_current_task);
    if(timeout!=-1){
        set_deadline((unsigned)timeout);
        native_ros_timer_insert((native_ros_link*)&native_ros_current_task->timer);
    }
    return native_ros_schedule();
}
BODY(native_ros_wup_tsk)
int native_ros_wup_tsk_body(int id)
{
    if(id<=0)return -35;
    if(id>8)return -52;
    volatile native_ros_sync_task *task=native_ros_wakeup_root+id;
    if(!task->entry)return -52;
    if(task==native_ros_current_task || (task->state&16))return -63;
    if(task->wake_count)return -73;
    if(!(task->state&4)){task->wake_count+=1;return 0;}
    unsigned flags=task->wait_flags;
    if(!(flags&1))return 0;
    task->state&=~4u;task->wait_flags=flags&~1u;
    if(!task->context_flags)*(volatile unsigned*)task->saved_sp=0;
    native_ros_queue_remove((native_ros_link*)&task->timer);
    native_ros_queue_move((native_ros_link*)&native_ros_ready_queues[task->priority],(native_ros_link*)task);
    native_ros_schedule();return 0;
}
BODY(native_ros_can_wup)
int native_ros_can_wup_body(volatile unsigned *output,int id)
{
    if(id<0 || (!id && native_cpu_lock_depth))return -35;
    if(id>8)return -52;
    volatile native_ros_sync_task *task=id?native_ros_cancel_wakeup_root+id:native_ros_current_task;
    if(!task->entry)return -52;
    if(task->state&16)return -63;
    *output=task->wake_count;task->wake_count=0;
    return 0;
}
SERVICE(native_ros_set_tim,volatile native_ros_time *time)
SERVICE(native_ros_get_tim,volatile native_ros_time *time)
SERVICE(native_ros_dly_tsk,int delay)
SERVICE(native_ros_tslp_tsk,int timeout)
SERVICE(native_ros_wup_tsk,int id)
SERVICE(native_ros_can_wup,volatile unsigned *output,int id)
