/* SPDX-License-Identifier: Apache-2.0
 * Callback queue, cyclic rearm and interrupt-exit policy are C. Callbacks
 * enter by RETI and must finish through ret_tmr, not an ordinary C return.
 */
#include "native_ros_timer.h"
#include "native_ros_cpu_frame.h"
_Static_assert(offsetof(native_ros_callback,handler)==ROS_CB_HANDLER,"callback entry");
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))
#define INLINE static __attribute__((always_inline)) inline
/* An aligned callback address occupies R4 when no control tag applies. */
enum irq_result { IRQ_RESUME=0, IRQ_SAVE=1, IRQ_SELECT=2 };
_Static_assert(_Alignof(native_ros_callback)>IRQ_SELECT,"callback pointer tag");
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
ROS_QUEUE_ENTRY(native_ros_callback_insert,(node),native_ros_link *node)
INLINE void complete_callback(volatile native_ros_callback *cb)
{
    cb->link.next->previous=cb->link.previous;
    cb->link.previous->next=cb->link.next;
    cb->link.next=(native_ros_link*)cb;cb->link.previous=(native_ros_link*)cb;
    if(!(cb->flags&ROS_HNDR_CYC))return;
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
        if(cb->flags&ROS_HNDR_CYC){
            if(!cb->enabled){complete_callback(cb);continue;}
        }else cb->flags&=~(unsigned)ROS_HNDR_ALM;
        unsigned depth=(unsigned)native_cpu_lock_depth+1;
        native_cpu_lock_depth=depth;native_ros_current_callback=cb;
        return (native_addr32)cb|((irq_action)depth<<32);
    }
    native_ros_status&=~ROS_IN_INTERRUPT;
    if(!(native_ros_status&ROS_DEFER_DISPATCH) && (native_ros_pending&ROS_RESCHEDULE)){
        volatile native_ros_sync_task *task=native_ros_current_task;
        if(task){task->context_flags|=ROS_FULL_CONTEXT;return IRQ_SAVE;}
        return IRQ_SELECT;
    }
    return IRQ_RESUME;
}
BODY(native_ros_ret_int)
irq_action native_ros_ret_int_body(void)
{
    native_cpu_lock_depth-=1;
    if(native_cpu_lock_depth)return IRQ_RESUME;
    return choose_exit();
}
BODY(native_ros_ret_tmr)
irq_action native_ros_ret_tmr_body(void)
{
    native_cpu_lock_depth-=1;
    volatile native_ros_callback *cb=native_ros_current_callback;
    if(!(cb->flags&ROS_HNDR_ALM))complete_callback(cb);
    return choose_exit();
}
/* The compiler saves R0. Keep the low PSR byte, then select IPL 7 with
 * IE set. The register constraint preserves the two separate logical
 * operations without emitting an instruction. See the linked frame audit.
 *
 * POPN restores R0 and the SP adjustment releases the interrupted
 * CALL slot. The C policy CALL must reuse that exact word. Its R4:R5
 * result is live through the transfer to native_ros_irq_finish, which
 * may resume another task. Reject spills, extra stack words or a RET. */
#define IRQ_ENTRY(n) \
 __attribute__((noinline,section(".c_" #n))) void n(void) \
 { \
    register unsigned status __asm__("r0"); \
    __asm__ volatile("ld.w %0, %%psr" : "=r"(status) :: "memory"); \
    status&=255; \
    __asm__ volatile("" : "+r"(status)); \
    status|=0x710; \
    __asm__ volatile("ld.w %%psr, %0\npopn %%r0\nadd %%sp, 1" \
        :: "r"(status) : "memory","cc"); \
    register irq_action outgoing __asm__("r4")=n##_body(); \
    __asm__ volatile("jp native_ros_irq_finish" :: "r"(outgoing) : "memory"); \
    __builtin_unreachable(); \
 }
IRQ_ENTRY(native_ros_ret_int)
IRQ_ENTRY(native_ros_ret_tmr)

/* 0 = restore interrupted frame, 1 = save current then schedule,
 * 2 = select without a current task, aligned pointer = enter callback.
 * R4:R5 is the private policy result delivered by JP, without a C call.
 * The private action word occupies dead CALL scratch below the live PSR/PC.
 */
__attribute__((noinline,section(".cpu_native_ros_irq_finish")))
void native_ros_irq_finish(void)
{
    register unsigned action __asm__("r4");
    register unsigned depth __asm__("r5");
    /* Capture the return registers without changing the live frame. */
    __asm__ volatile("" : "=r"(action), "=r"(depth));
    if(action<=IRQ_SELECT){
        /* Reserve the retired PC slot below the live PSR/PC on this
         * task. R13 holds the address while the IRQ bank is active. */
        __asm__ volatile("sub %%sp, 1" ::: "memory");
        volatile native_addr32 *pending=__builtin_stack_address();
        *pending=action;
        register volatile native_addr32 *return_sp __asm__("r13")=pending;
        register native_addr32 *tail __asm__("r14");
        /* The IRQ stack holds both accumulators and R0..R14. R6 and
         * R7 are scratch until POPN reloads the interrupted bank. Keep
         * the pending slot in R13 across the stack change and publish
         * the new top before any register restoration. */
        __asm__ volatile("" :: "r"(return_sp) : "memory");
        register volatile native_addr32 *top __asm__("r6")=&native_ros_irq_stack;
        register native_addr32 active __asm__("r7")=*top;
        __asm__ volatile("ld.w %%sp, %0" : "+r"(active) : "r"(top) : "memory");
        active+=sizeof(native_ros_irq_frame);
        __asm__ volatile("" :: "r"(active), "r"(top) : "memory");
        *top=active;
        __asm__ volatile(
          "popn %%r1\nld.w %%alr, %%r1\nld.w %%ahr, %%r0\npopn %%r12\n"
          "ld.w %0, %%sp\nld.w %%sp, %1"
          : "=r"(tail) : "r"(return_sp) : "memory");
        /* The same SP is active again. R0..R12 and both accumulators
         * have already been restored. Only R13 may receive the action.
         * R14 points at the final two words of the interrupted bank. */
        register native_addr32 request __asm__("r13")=*pending;
        __asm__ volatile("add %%sp, 1" :: "r"(request), "r"(tail) : "cc","memory");
        /* R13 is the selector until an exit has been chosen. Each exit
         * makes its own pair of C loads from words 13 and 14 in that
         * order. An immediate-only dependency prevents the optimizer
         * from hoisting a load across the choice. No stack access or
         * return instruction may separate these two reads. */
#define IRQ_TERMINAL(tag,transfer) do { \
    __asm__ volatile("" : "+r"(tail) : "i"(tag) : "memory"); \
    const volatile native_addr32 *last=tail; \
    register native_addr32 saved_r13 __asm__("r13")=last[0]; \
    register native_addr32 saved_r14 __asm__("r14")=last[1]; \
    __asm__ volatile(transfer :: "r"(saved_r13), "r"(saved_r14) : "memory"); \
    __builtin_unreachable(); \
} while (0)
        switch(request){
        case IRQ_SELECT:
            IRQ_TERMINAL(IRQ_SELECT,"jp native_ros_schedule_select");
        case IRQ_SAVE:
            IRQ_TERMINAL(IRQ_SAVE,"pushn %%r15\nld.w %%r1, %%alr\nld.w %%r0, %%ahr\n"
                                  "pushn %%r1\njp native_ros_schedule_save_context");
        default:
            IRQ_TERMINAL(IRQ_RESUME,"reti");
        }
#undef IRQ_TERMINAL
    }else{
        __asm__ volatile(
          "ld.w %%r0, %0\n" ROS_CPU_PTR_REG("%%r2",ROS_LOCK_LOW) "ld.w %%r3, %1\n"
          "ext " ROS_TEXT(ROS_CB_HANDLER) "\nld.w %%r1, [%%r0]\nsub %%sp, 2\n"
          "ld.w [%%sp+1], %%r1\nld.w %%r1, %%psr\nld.w [%%sp+0], %%r1\nreti\n"
          :: "r"(action), "r"(depth) : "memory");
    }
    __builtin_unreachable();
}
