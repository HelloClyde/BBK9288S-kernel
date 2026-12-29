/* SPDX-License-Identifier: Apache-2.0
 * Factory time, delay, sleep and queued-wakeup semantics. Service entries
 * use the existing PSR/RETI CPU contract; the policy and state changes are C.
 */
#include "native_ros_task_contract.h"
#include "native_ros_sync.h"
#include "native_ros_service.h"
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))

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
    if((short)time->epoch<0)return ROS_E_PAR;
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
    if(native_cpu_lock_depth || (native_ros_status&ROS_DISPATCH_DISABLED))return ROS_E_CTX;
    if(delay<=0)return ROS_E_PAR;
    set_deadline((unsigned)delay);
    volatile native_ros_sync_task *task=native_ros_current_task;
    task->state|=ROS_TASK_WAITING;task->wait_flags|=ROS_WAIT_DELAY;
    native_ros_queue_remove((native_ros_link*)&native_ros_current_task->ready_or_wait);
    native_ros_timer_insert((native_ros_link*)&native_ros_current_task->timer);
    return native_ros_schedule();
}
BODY(native_ros_tslp_tsk)
int native_ros_tslp_tsk_body(int timeout)
{
    if(native_cpu_lock_depth || (native_ros_status&ROS_DISPATCH_DISABLED))return ROS_E_CTX;
    if(timeout<ROS_TMO_FEVR)return ROS_E_PAR;
    volatile native_ros_sync_task *task=native_ros_current_task;
    if(task->wake_count){task->wake_count-=1;return 0;}
    if(timeout==ROS_TMO_POL)return ROS_E_TMOUT;
    task->state|=ROS_TASK_WAITING;task->wait_flags|=ROS_WAIT_SLEEP;
    native_ros_queue_remove((native_ros_link*)&native_ros_current_task->ready_or_wait);
    if(timeout!=ROS_TMO_FEVR){
        set_deadline((unsigned)timeout);
        native_ros_timer_insert((native_ros_link*)&native_ros_current_task->timer);
    }
    return native_ros_schedule();
}
BODY(native_ros_wup_tsk)
int native_ros_wup_tsk_body(int id)
{
    if(id<=0)return ROS_E_ID;
    if(id>ROS_TASK_LIMIT)return ROS_E_NOEXS;
    volatile native_ros_sync_task *task=native_ros_wakeup_root+id;
    if(!task->entry)return ROS_E_NOEXS;
    if(task==native_ros_current_task || (task->state&ROS_TASK_DORMANT))return ROS_E_OBJ;
    if(task->wake_count)return ROS_E_QOVR;
    if(!(task->state&ROS_TASK_WAITING)){task->wake_count+=1;return 0;}
    unsigned flags=task->wait_flags;
    if(!(flags&ROS_WAIT_SLEEP))return 0;
    task->state&=~ROS_TASK_WAITING;task->wait_flags=flags&~ROS_WAIT_SLEEP;
    if(!task->context_flags)native_ros_write_wait_result(task,0);
    native_ros_queue_remove((native_ros_link*)&task->timer);
    native_ros_queue_move((native_ros_link*)&native_ros_ready_queues[task->priority],(native_ros_link*)&task->ready_or_wait);
    native_ros_schedule();return 0;
}
BODY(native_ros_can_wup)
int native_ros_can_wup_body(volatile unsigned *output,int id)
{
    if(id<0 || (!id && native_cpu_lock_depth))return ROS_E_ID;
    if(id>ROS_TASK_LIMIT)return ROS_E_NOEXS;
    volatile native_ros_sync_task *task=id?native_ros_cancel_wakeup_root+id:native_ros_current_task;
    if(!task->entry)return ROS_E_NOEXS;
    if(task->state&ROS_TASK_DORMANT)return ROS_E_OBJ;
    *output=task->wake_count;task->wake_count=0;
    return 0;
}
ROS_SERVICE(native_ros_set_tim,(time),volatile native_ros_time *time)
ROS_SERVICE(native_ros_get_tim,(time),volatile native_ros_time *time)
ROS_SERVICE(native_ros_dly_tsk,(delay),int delay)
ROS_SERVICE(native_ros_tslp_tsk,(timeout),int timeout)
ROS_SERVICE(native_ros_wup_tsk,(id),int id)
ROS_SERVICE(native_ros_can_wup,(output,id),volatile unsigned *output,int id)
