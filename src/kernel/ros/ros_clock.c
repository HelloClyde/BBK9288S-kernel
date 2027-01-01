/* SPDX-License-Identifier: Apache-2.0
 * Clock expiry and IRQ-entry state are C. CPU-only veneers retain the
 * factory PSR and saved-register contracts, including the special ent_int.
 */
#include "native_ros_registry.h"
#include "native_ros_irq.h"
#include "native_ros_cpu_frame.h"
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))

BODY(native_ros_sys_clk)
void native_ros_sys_clk_body(void)
{
    unsigned epoch=native_ros_tick_epoch,old=native_ros_tick;
    unsigned now=old+native_ros_tick_step;native_ros_tick=now;
    if(now<old){++epoch;native_ros_tick_epoch=epoch;}
    /* Keep the full register value 65536 after halfword epoch wrap. */
    for(;;){
        native_ros_link *timer=native_ros_timer_queue.next;
        if(timer==(native_ros_link*)&native_ros_timer_queue)break;
        volatile native_ros_sync_task *task=native_ros_task_from_timer(timer);
        if((int)task->epoch>(int)epoch)break;
        if((int)task->epoch==(int)epoch && task->deadline>=now)break;
        task->state&=~ROS_TASK_WAITING;
        native_ros_write_wait_result(task,task->wait_flags==ROS_WAIT_DELAY?0:(unsigned)-85);
        task->wait_flags=0;
        timer->next->previous=timer->previous;timer->previous->next=timer->next;
        timer->next=timer;timer->previous=timer;
        native_ros_link *node=(native_ros_link*)task;
        node->next->previous=node->previous;node->previous->next=node->next;
        volatile native_ros_link *head=&native_ros_ready_queues[task->priority];
        native_ros_link *last=head->previous;
        node->next=(native_ros_link*)head;node->previous=last;
        last->next=node;head->previous=node;
        native_ros_pending|=ROS_RESCHEDULE;
    }
    for(;;){
        native_ros_link *node=native_ros_callback_queue.next;
        if(node==(native_ros_link*)&native_ros_callback_queue)break;
        volatile native_ros_callback *cb=(void*)node;
        if((int)cb->deadline_epoch>(int)epoch)break;
        if((int)cb->deadline_epoch==(int)epoch && cb->deadline>now)break;
        node->next->previous=node->previous;node->previous->next=node->next;
        volatile native_ros_link *head=&native_ros_pending_callbacks;
        native_ros_link *last=head->previous;
        node->next=(native_ros_link*)head;node->previous=last;
        last->next=node;head->previous=node;
    }
}
/* The IRQ wrapper owns the caller return PC. Save R0..R5 first and
 * move the live PSR into R0 before entering the private continuation.
 * The incomplete save cannot be used as a stand-alone return frame. */
enum { CLOCK_PSR_KEEP=0xffu, CLOCK_PSR_SET=0x710u };
__attribute__((noinline,section(".c_native_ros_sys_clk")))
void native_ros_sys_clk(void)
{
    __asm__ volatile("pushn %r5\nld.w %r0, %psr");
    __builtin_unreachable();
}

/* Enter only by fall-through, without a CALL. The compiler saves R0
 * on the interrupted stack before applying the two masks. R0 contains
 * the original PSR at this point. The private CALL returns on this
 * stack, so the CPU exit consumes both the PSR and the R0..R5 bank.
 * The clock audit checks adjacency, per-symbol extents, register order
 * and both emitters. The empty constraints emit no bytes. */
__attribute__((used,noinline,section(".c_native_ros_sys_clk")))
static void ros_clock_masked(void)
{
    register unsigned mask __asm__("r0");
    __asm__ volatile("" : "=r"(mask) :: "memory");
    mask&=CLOCK_PSR_KEEP;
    __asm__ volatile("" : "+r"(mask));
    mask|=CLOCK_PSR_SET;
    __asm__ volatile("ld.w %%psr, %0" :: "r"(mask) : "memory","cc");
    native_ros_sys_clk_body();
    __asm__ volatile("popn %%r0\nld.w %%psr, %%r0\npopn %%r5\nret" ::: "memory");
    __builtin_unreachable();
}

BODY(native_ros_ent_int)
unsigned native_ros_ent_int_body(void)
{
    unsigned depth=(unsigned)native_cpu_lock_depth+1;
    native_cpu_lock_depth=depth;native_ros_status|=ROS_IN_INTERRUPT;
    return depth;
}
/* This entry must preserve every interrupted register before it may use
 * the IRQ stack. Constrain the address calculation to R0 and R1, which
 * the compiler saves together. interrupted_sp points to this eight-byte
 * pair. The linked instruction audit rejects any extra scratch register.
 *
 * The stack switch saves the remaining interrupted state in the IRQ
 * bank before calling the C depth handler. R1 holds the published frame,
 * R2 the interrupted SP and R3 the original PSR across that ordinary
 * call. The C33 ABI preserves all three. The entry audit requires each
 * bank change and rejects additional spill slots or register moves. */
__attribute__((noinline,section(".c_native_ros_ent_int")))
void native_ros_ent_int(void)
{
    register native_addr32 interrupted_sp __asm__("r1")=(native_addr32)__builtin_stack_address();
    /* Keep the entry address numeric. The later publication uses the
     * linked symbol for the same slot. Reusing one expression for both
     * can cache the address in R10 before PUSHN saves interrupted R10. */
    register volatile native_addr32 *irq_top __asm__("r0")=
        (volatile native_addr32 *)ROS_CPU_ADDR(ROS_IRQ_SP_LOW);
    register native_addr32 active __asm__("r1");
    register unsigned irq_status __asm__("r5");
    __asm__ volatile("" : "+r"(interrupted_sp), "+r"(irq_top) :: "memory");
    register native_addr32 irq_sp __asm__("r0")=*irq_top;
    /* The IRQ bank currently begins at saved R0, before AHR/ALR.
     * PUSHN captured the SP pointers in R0/R1. Replace those slots with
     * the caller values saved by the compiler on the interrupted stack.
     * Keep R2 as a CPU operand here. Adding it to the allocation set
     * would extend the interrupted frame from two words to three.
     * R1 and R2 both point at that pair. Read the original R0 first,
     * then use the last read to replace R1. R2 remains the task-stack
     * pointer throughout the depth handler. The empty constraints fix
     * the transfer registers without adding code or stack slots. */
    __asm__ volatile("ld.w %%sp, %1\npushn %%r14\nld.w %%r2, %0"
          : "+r"(interrupted_sp) : "r"(irq_sp) : "memory");
    const volatile native_addr32 *interrupted=(const volatile native_addr32 *)interrupted_sp;
    volatile native_addr32 *bank=__builtin_stack_address();
    register native_addr32 saved0 __asm__("r0")=interrupted[0];
    __asm__ volatile("" :: "r"(saved0) : "memory");
    bank[0]=saved0;
    register native_addr32 saved1 __asm__("r1")=interrupted[1];
    __asm__ volatile("" :: "r"(saved1) : "memory");
    bank[1]=saved1;
    __asm__ volatile("ld.w %%r0, %%ahr\nld.w %%r1, %%alr\npushn %%r1" ::: "r0", "r1", "memory");
    irq_top=&native_ros_irq_stack;
    __asm__ volatile("ld.w %0, %%sp" : "=r"(active) : "r"(irq_top) : "memory");
    /* Publish the 68-byte frame before masking IE. The body returns
     * the depth in R4. The interrupted context has its own R4 slot. */
    *irq_top=active;
    __asm__ volatile("ld.w %%r3, %%psr\nld.w %0, %%r3"
      : "=r"(irq_status) :: "memory");
    irq_status&=~C33_PSR_IE;
    __asm__ volatile("ld.w %%psr, %0" :: "r"(irq_status) : "memory","cc");
    register unsigned depth __asm__("r4")=native_ros_ent_int_body();
    register const volatile native_ros_irq_frame *saved __asm__("r1")=
        (const volatile native_ros_irq_frame *)active;

    /* Copy the saved PSR out of R3 before reloading interrupted R3. */
    __asm__ volatile("ld.w %0, %%r3\n" ROS_IRQ_LOAD(3,ROS_IRQ_R3)
        : "=r"(irq_status) : "r"(saved), "r"(depth) : "memory");
    register unsigned acc __asm__("r6")=saved->ahr;
    __asm__ volatile("ld.w %%ahr, %0" :: "r"(acc) : "memory");
    acc=saved->alr;
    __asm__ volatile("ld.w %%alr, %0" :: "r"(acc) : "memory");
    /* The original caller observes R6 through R14 unchanged. Bind
     * each value until RET to prevent scratch or address substitutions. */
    register unsigned r6 __asm__("r6")=saved->registers[6];
    register unsigned r7 __asm__("r7")=saved->registers[7];
    register unsigned r8 __asm__("r8")=saved->registers[8];
    register unsigned r9 __asm__("r9")=saved->registers[9];
    register unsigned r10 __asm__("r10")=saved->registers[10];
    register unsigned r11 __asm__("r11")=saved->registers[11];
    register unsigned r12 __asm__("r12")=saved->registers[12];
    register unsigned r13 __asm__("r13")=saved->registers[13];
    register unsigned r14 __asm__("r14")=saved->registers[14];
    __asm__ volatile("ld.w %%sp, %%r2\nadd %%sp, 2\n"
        :: "r"(depth), "r"(saved), "r"(irq_status), "r"(r6), "r"(r7), "r"(r8),
           "r"(r9), "r"(r10), "r"(r11), "r"(r12), "r"(r13), "r"(r14) : "memory");
    /* Factory depth is in 1..256, so its ADD clears all four flags.
     * Write PSR before reloading interrupted R5 without changing flags. */
    irq_status&=~15u;
    __asm__ volatile("ld.w %%psr, %0" :: "r"(irq_status) : "memory","cc");
    register unsigned interrupted_r5 __asm__("r5")=saved->registers[5];
    __asm__ volatile("ret"
        :: "r"(depth), "r"(saved), "r"(interrupted_r5), "r"(r6), "r"(r7), "r"(r8),
           "r"(r9), "r"(r10), "r"(r11), "r"(r12), "r"(r13), "r"(r14) : "memory");
    __builtin_unreachable();
}
