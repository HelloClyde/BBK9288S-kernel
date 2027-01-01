/* SPDX-License-Identifier: Apache-2.0
 * Queue/semaphore algorithms are C. Service entries retain the required
 * PSR/stack/RETI ABI boundary; no factory body or opcode arrays are embedded.
 */
#include "native_ros_registry.h"
#include "native_ros_sync.h"
#include "native_ros_cpu_frame.h"
#define FN(n) __attribute__((section(".c_" #n)))
#include "native_ros_service.h"
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))

BODY(native_ros_queue_move)
native_ros_link *native_ros_queue_move_body(native_ros_link *head,native_ros_link *node)
{
    volatile native_ros_link *n=node,*h=head;
    n->previous->next=n->next;n->next->previous=n->previous;
    n->next=head;n->previous=h->previous;
    native_ros_link *previous=h->previous;
    previous->next=node;h->previous=node;
    return previous;
}
BODY(native_ros_queue_remove)
native_ros_link *native_ros_queue_remove_body(native_ros_link *node)
{
    volatile native_ros_link *n=node;
    n->previous->next=n->next;
    native_ros_link *previous=n->previous;n->next->previous=previous;
    n->next=node;n->previous=node;
    return previous;
}
BODY(native_ros_timer_insert)
native_ros_link *native_ros_timer_insert_body(native_ros_link *node)
{
    
    volatile native_ros_sync_task *task=native_ros_task_from_timer(node);
    native_ros_link *cursor=native_ros_timer_queue.next;
    while(cursor!=(native_ros_link*)&native_ros_timer_queue){
        volatile native_ros_sync_task *other=native_ros_task_from_timer(cursor);
        if(other->epoch>task->epoch)break;
        if(other->epoch==task->epoch && other->deadline>task->deadline)break;
        cursor=cursor->next;
    }
    node->next=cursor;node->previous=cursor->previous;
    native_ros_link *previous=cursor->previous;
    previous->next=node;cursor->previous=node;
    return previous;
}
__attribute__((used)) ROS_QUEUE_ENTRY(native_ros_queue_move,(head,node),native_ros_link *head,native_ros_link *node)
__attribute__((used)) ROS_QUEUE_ENTRY(native_ros_queue_remove,(node),native_ros_link *node)
__attribute__((used)) ROS_QUEUE_ENTRY(native_ros_timer_insert,(node),native_ros_link *node)

/* Kernel service entries push PSR above the caller PC, mask to IPL 7, and
 * finish with RETI. Ordinary C's RET cannot implement that atomic restore. */

ROS_SERVICE(native_ros_sig_sem,(id),int id)
ROS_SERVICE(native_ros_twai_sem,(id,timeout),int id,int timeout)

BODY(native_ros_sig_sem)
int native_ros_sig_sem_body(int id)
{
    if(id<=0)return -35;
    if(id>ROS_SEM_LAST)return -52;
    volatile native_ros_semaphore *sem=native_ros_semaphore_signal_root+id;
    if(sem->count>=sem->maximum)return -73;
    native_ros_link *node=sem->wait.next;
    if(node==(native_ros_link*)sem){sem->count+=1;return 0;}
    volatile native_ros_sync_task *task=(void*)node;
    task->state&=~ROS_TASK_WAITING;task->wait_flags&=~ROS_WAIT_SEMAPHORE;
    if(task->context_flags==0)native_ros_write_wait_result(task,0);
    native_ros_queue_remove((native_ros_link*)&task->timer);
    native_ros_link *ready=(native_ros_link*)&native_ros_ready_queues[task->priority];
    native_ros_queue_move(ready,node);
    native_ros_schedule();return 0;
}
BODY(native_ros_twai_sem)
int native_ros_twai_sem_body(int id,int timeout)
{
    if(native_cpu_lock_depth || (native_ros_status&ROS_DISPATCH_DISABLED))return -69;
    if(id<=0)return -35;
    if(id>ROS_SEM_LAST)return -52;
    if(timeout<ROS_SEM_WAIT_FOREVER)return -33;
    volatile native_ros_semaphore *sem=native_ros_semaphore_wait_root+id;
    if(sem->count){sem->count-=1;return 0;}
    if(timeout==ROS_SEM_POLL)return -85;
    volatile native_ros_sync_task *task=native_ros_current_task;
    task->state|=ROS_TASK_WAITING;task->wait_flags|=ROS_WAIT_SEMAPHORE;
    native_ros_queue_move((native_ros_link*)sem,(native_ros_link*)task);
    if(timeout!=ROS_SEM_WAIT_FOREVER){
        task=native_ros_current_task;
        native_u16 epoch=native_ros_tick_epoch;task->epoch=epoch;
        native_u32 now=native_ros_tick;
        if(now+(unsigned)timeout<now)task->epoch=(native_u16)(epoch+1);
        task=native_ros_current_task;
        task->deadline=native_ros_tick+(unsigned)timeout;
        native_ros_timer_insert((native_ros_link*)&task->timer);
    }
    return native_ros_schedule();
}
FN(native_ros_vchg_semcnt)
int native_ros_vchg_semcnt(int id,unsigned char count)
{
    /* Keep the zero case separate. The original ABI leaves Z set
     * on ID 0. Merging id <= 0 selects CMP id,1 with this backend. */
    if(id<0)return -35;
    if(id>ROS_SEM_LAST)return -52;
    if(id==0)return -35;
    /* The factory keeps ALR/AHR live on success too. Split the 12-byte
     * stride into the wait link and the count word so C33 emits two
     * shifts instead of a multiply through the accumulator. */
    _Static_assert(sizeof(native_ros_semaphore)==sizeof(native_ros_link)+sizeof(native_u32),
                   "semaphore link and count word");
    unsigned index=(unsigned)id-1;
    volatile native_u8 *base=(volatile native_u8 *)&native_ros_semaphores;
    volatile native_ros_semaphore *sem=(volatile native_ros_semaphore *)
        (base+index*sizeof(native_ros_link)+index*sizeof(native_u32));
    sem->maximum=count;sem->count=count;return 0;
}
FN(native_ros_isig_sem)
int native_ros_isig_sem(int id){return native_ros_sig_sem(id);}
