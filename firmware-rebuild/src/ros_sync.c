/* SPDX-License-Identifier: Apache-2.0
 * Queue/semaphore algorithms are C. Naked entries contain only the required
 * PSR/stack/RETI ABI boundary; no factory body or opcode arrays are embedded.
 */
#include "native_ros_sync.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))

/* Loads/stores and CALL do not modify the C33 condition codes. Mask IE while
 * changing intrusive links, then restore the exact entry PSR as the final CPU
 * operation before RET. The original scratch slot is in the current TCB.
 */
#define QUEUE_BOUNDARY(n,...) \
 FN(n) __attribute__((naked)) native_ros_link *n(__VA_ARGS__) { \
 __asm__ volatile( \
 "ext 4492\next 7672\nld.w %r4, [%r15]\n" \
 "ld.w %r5, %psr\next 68\nld.w [%r4], %r5\n" \
 "ext 1023\nand %r5, -17\nld.w %psr, %r5\n" \
 "call " #n "_body\n" \
 "ext 4492\next 7672\nld.w %r5, [%r15]\n" \
 "ext 68\nld.w %r5, [%r5]\nld.w %psr, %r5\nret\n"); }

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
native_ros_link *native_ros_queue_remove_body(native_ros_link *node,native_ros_link *unused)
{
    (void)unused;volatile native_ros_link *n=node;
    n->previous->next=n->next;
    native_ros_link *previous=n->previous;n->next->previous=previous;
    n->next=node;n->previous=node;
    return previous;
}
BODY(native_ros_timer_insert)
native_ros_link *native_ros_timer_insert_body(native_ros_link *node,native_ros_link *unused)
{
    (void)unused;
    volatile native_ros_sync_task *task=(void*)((native_u8*)node-8);
    native_ros_link *cursor=native_ros_timer_queue.next;
    while(cursor!=(native_ros_link*)&native_ros_timer_queue){
        volatile native_ros_sync_task *other=(void*)((native_u8*)cursor-8);
        if(other->epoch>task->epoch)break;
        if(other->epoch==task->epoch && other->deadline>task->deadline)break;
        cursor=cursor->next;
    }
    node->next=cursor;node->previous=cursor->previous;
    native_ros_link *previous=cursor->previous;
    previous->next=node;cursor->previous=node;
    return previous;
}
QUEUE_BOUNDARY(native_ros_queue_move,native_ros_link *head,native_ros_link *node)
QUEUE_BOUNDARY(native_ros_queue_remove,native_ros_link *node)
QUEUE_BOUNDARY(native_ros_timer_insert,native_ros_link *node)

/* Kernel service entries push PSR above the caller PC, mask to IPL 7, and
 * finish with RETI. Ordinary C's RET cannot implement that atomic restore. */
#define SERVICE_BOUNDARY(n,...) \
 FN(n) __attribute__((naked)) int n(__VA_ARGS__) { \
 __asm__ volatile("ld.w %r4, %psr\nsub %sp, 1\nld.w [%sp+0], %r4\n" \
 "ext 3\nand %r4, -1\next 28\nor %r4, 0\nld.w %psr, %r4\n" \
 "call " #n "_body\nreti\n"); }

SERVICE_BOUNDARY(native_ros_sig_sem,int id)
SERVICE_BOUNDARY(native_ros_twai_sem,int id,int timeout)

BODY(native_ros_sig_sem)
int native_ros_sig_sem_body(int id,int unused)
{
    (void)unused;
    if(id<=0)return -35;
    if(id>8)return -52;
    volatile native_ros_semaphore *sem=native_ros_semaphore_signal_root+id;
    if(sem->count>=sem->maximum)return -73;
    native_ros_link *node=sem->wait.next;
    if(node==(native_ros_link*)sem){sem->count+=1;return 0;}
    volatile native_ros_sync_task *task=(void*)node;
    task->state&=~4u;task->wait_flags&=~0x20u;
    if(task->context_flags==0)*(volatile unsigned*)task->saved_sp=0;
    native_ros_queue_remove((native_ros_link*)&task->timer);
    native_ros_link *ready=(native_ros_link*)&native_ros_ready_queues[task->priority];
    native_ros_queue_move(ready,node);
    native_ros_schedule();return 0;
}
BODY(native_ros_twai_sem)
int native_ros_twai_sem_body(int id,int timeout)
{
    if(native_cpu_lock_depth || (native_ros_status&1))return -69;
    if(id<=0)return -35;
    if(id>8)return -52;
    if(timeout<=-2)return -33;
    volatile native_ros_semaphore *sem=native_ros_semaphore_wait_root+id;
    if(sem->count){sem->count-=1;return 0;}
    if(timeout==0)return -85;
    volatile native_ros_sync_task *task=native_ros_current_task;
    task->state|=4;task->wait_flags|=0x20;
    native_ros_queue_move((native_ros_link*)sem,(native_ros_link*)task);
    if(timeout!=-1){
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
    if(id<=0)return -35;
    if(id>8)return -52;
    volatile native_ros_semaphore *sem=&native_ros_semaphores[id-1];
    sem->maximum=count;sem->count=count;return 0;
}
FN(native_ros_isig_sem)
int native_ros_isig_sem(int id){return native_ros_sig_sem(id);}
