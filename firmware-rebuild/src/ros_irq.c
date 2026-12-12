/* SPDX-License-Identifier: Apache-2.0
 * Callback queue, cyclic rearm and interrupt-exit policy are C. Callbacks
 * enter by RETI and must finish through ret_tmr, not an ordinary C return.
 */
#include "native_ros_irq.h"
#define FN(n) __attribute__((section(".c_" #n),naked))
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))
#define INLINE static __attribute__((always_inline)) inline
/* Private C return pair R4/R5: action plus the untruncated callback depth. */
typedef unsigned long long irq_action;
_Static_assert(sizeof(irq_action)==8,"C33 return-pair ABI");

BODY(native_ros_callback_insert)
native_ros_link *native_ros_callback_insert_body(native_ros_link *node)
{
    volatile native_ros_callback *cb=(void*)node;
    native_ros_link *cursor=native_ros_callback_queue.next;
    while(cursor!=(native_ros_link*)&native_ros_callback_queue){
        volatile native_ros_callback *other=(void*)cursor;
        if(other->deadline_epoch>cb->deadline_epoch)break;
        if(other->deadline_epoch==cb->deadline_epoch && other->deadline>cb->deadline)break;
        cursor=cursor->next;
    }
    node->next=cursor;node->previous=cursor->previous;
    native_ros_link *previous=cursor->previous;previous->next=node;cursor->previous=node;
    return previous;
}
FN(native_ros_callback_insert)
native_ros_link *native_ros_callback_insert(native_ros_link *node)
{
    __asm__ volatile("ext 4492\next 7672\nld.w %r4, [%r15]\nld.w %r5, %psr\n"
      "ext 68\nld.w [%r4], %r5\next 1023\nand %r5, -17\nld.w %psr, %r5\n"
      "call native_ros_callback_insert_body\next 4492\next 7672\nld.w %r5, [%r15]\n"
      "ext 68\nld.w %r5, [%r5]\nld.w %psr, %r5\nret\n");
}
INLINE void complete_callback(volatile native_ros_callback *cb)
{
    cb->link.next->previous=cb->link.previous;
    cb->link.previous->next=cb->link.next;
    cb->link.next=(native_ros_link*)cb;cb->link.previous=(native_ros_link*)cb;
    if(!(cb->flags&1))return;
    cb->deadline_epoch=(native_u16)(native_ros_tick_epoch+cb->period_epoch);
    native_u32 now=native_ros_tick;
    native_u32 deadline=now+cb->period_tick;cb->deadline=deadline;
    /* Factory quirk: carry reloads the period epoch, not the epoch sum. */
    if(deadline<now)cb->deadline_epoch=(native_u16)(cb->period_epoch+1);
    native_ros_callback_insert_body((native_ros_link*)cb);
}
INLINE irq_action choose_exit(void)
{
    for(;;){
        native_ros_link *node=native_ros_pending_callbacks.next;
        if(node==(native_ros_link*)&native_ros_pending_callbacks)break;
        volatile native_ros_callback *cb=(void*)node;
        if(cb->flags&1){
            if(!cb->enabled){complete_callback(cb);continue;}
        }else cb->flags&=~2u;
        unsigned depth=(unsigned)native_cpu_lock_depth+1;
        native_cpu_lock_depth=depth;native_ros_current_callback=cb;
        return (native_addr32)cb|((irq_action)depth<<32);
    }
    native_ros_status&=~4u;
    if(!(native_ros_status&7) && (native_ros_pending&1)){
        volatile native_ros_sync_task *task=native_ros_current_task;
        if(task){task->context_flags|=1;return 1;}
        return 2;
    }
    return 0;
}
BODY(native_ros_ret_int)
irq_action native_ros_ret_int_body(void)
{
    native_cpu_lock_depth-=1;
    if(native_cpu_lock_depth)return 0;
    return choose_exit();
}
BODY(native_ros_ret_tmr)
irq_action native_ros_ret_tmr_body(void)
{
    native_cpu_lock_depth-=1;
    volatile native_ros_callback *cb=native_ros_current_callback;
    if(!(cb->flags&2))complete_callback(cb);
    return choose_exit();
}
#define IRQ_ENTRY(n) \
 FN(n) void n(void) { __asm__ volatile("pushn %r0\nld.w %r0, %psr\n" \
 "ext 3\nand %r0, -1\next 28\nor %r0, 16\nld.w %psr, %r0\npopn %r0\nadd %sp, 1\n" \
 "call " #n "_body\njp native_ros_irq_finish\n"); }
IRQ_ENTRY(native_ros_ret_int)
IRQ_ENTRY(native_ros_ret_tmr)

/* 0 = restore interrupted frame, 1 = save current then schedule,
 * 2 = select without a current task, aligned pointer = enter callback.
 * The private action word occupies dead CALL scratch below the live PSR/PC.
 */
__attribute__((naked,section(".cpu_native_ros_irq_finish")))
void native_ros_irq_finish(void)
{
    __asm__ volatile(
      "cmp %r4, 2\njrugt .Lros_enter_callback\nsub %sp, 1\nld.w [%sp+0], %r4\n"
      "ld.w %r13, %sp\next 70\next 1656\nld.w %r0, 12\n" /* 02319E0C */
      "ld.w %r1, [%r0]\nld.w %sp, %r1\next 1\nadd %r1, 4\nld.w [%r0], %r1\n"
      "popn %r1\nld.w %alr, %r1\nld.w %ahr, %r0\npopn %r12\n"
      "ld.w %r14, %sp\nld.w %sp, %r13\nld.w %r13, [%sp+0]\nadd %sp, 1\n"
      "cmp %r13, 1\njreq .Lros_irq_save\ncmp %r13, 2\njreq .Lros_irq_select\n"
      "ld.w %r13, [%r14]+\nld.w %r14, [%r14]\nreti\n"
      ".Lros_irq_save:\nld.w %r13, [%r14]+\nld.w %r14, [%r14]\npushn %r15\n"
      "ld.w %r1, %alr\nld.w %r0, %ahr\npushn %r1\njp native_ros_schedule_save_context\n"
      ".Lros_irq_select:\nld.w %r13, [%r14]+\nld.w %r14, [%r14]\njp native_ros_schedule_select\n"
      ".Lros_enter_callback:\nld.w %r0, %r4\next 70\next 1656\nld.w %r2, 0\nld.w %r3, %r5\n"
      "ext 8\nld.w %r1, [%r0]\nsub %sp, 2\n"
      "ld.w [%sp+1], %r1\nld.w %r1, %psr\nld.w [%sp+0], %r1\nreti\n");
}
