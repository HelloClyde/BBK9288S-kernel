/* SPDX-License-Identifier: Apache-2.0
 * Factory ROS scheduler: three real entry paths share C policy logic.
 * CPU operations implement frame creation/restoration and SP/PSR
 * handoff. In particular, interrupt exits also enter save_context/select.
 */
#include "native_ros_cpu_frame.h"
#include "native_ros_task_contract.h"
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))

BODY(native_ros_schedule)
int native_ros_schedule_gate_body(void)
{
    unsigned deferred=native_ros_status&ROS_DEFER_DISPATCH;
    if(deferred)native_ros_pending|=ROS_RESCHEDULE;
    return deferred;
}
BODY(native_ros_schedule_save_context)
void native_ros_schedule_save_context_body(native_addr32 sp)
{
    volatile native_ros_sync_task *task=native_ros_current_task;
    task->saved_sp=sp;task->state|=ROS_TASK_SAVED;
}
/* The eight ready rings and their stop word are separate linker
 * objects. Only the first word of each ring is read during this scan.
 * The ninth word inspected is an int, never a ninth native_ros_link.
 * Use a C33 bus address for the cursor and an alias-safe volatile word
 * load, just as for the other linker-defined memory interfaces. */
typedef native_addr32 ros_queue_word __attribute__((may_alias));
extern volatile int native_ros_ready_sentinel;
_Static_assert(sizeof(native_ros_ready_queues)==64,"ready ring extent");
_Static_assert(offsetof(native_ros_link,next)==0,"first queue word");
_Static_assert(sizeof(ros_queue_word)==sizeof(native_ros_ready_sentinel),"stop word width");
BODY(native_ros_schedule_select)
native_addr32 native_ros_schedule_select_body(void)
{
    native_ros_pending&=~ROS_RESCHEDULE;
    volatile native_ros_link *head=native_ros_ready_queues;
    native_ros_link *node=head->next;
    for(;;){
        if(node==(native_ros_link*)head){
            native_addr32 cursor=(native_addr32)head+sizeof(native_ros_link);
            head=(volatile native_ros_link *)cursor;
            node=(native_ros_link *)*(volatile const ros_queue_word *)cursor;
            if((native_addr32)node==~0u){native_ros_current_task=0;return 0;}
            continue;
        }
        volatile native_ros_sync_task *task=(void*)node;
        if(task->state&ROS_TASK_SUSPENDED){node=node->next;continue;}
        native_ros_current_task=task;task->state=ROS_TASK_ACTIVE;
        /* TCBs are word-aligned (72-byte records). This private return tag
         * selects the CPU restore frame; it is never stored in saved_sp or
         * exposed through a native API. The original context bit is cleared
         * only when restoring the full interrupted-register frame. */
        native_addr32 tag=task->context_flags&ROS_FULL_CONTEXT;
        if(tag)task->context_flags&=~ROS_FULL_CONTEXT;
        return (native_addr32)task|tag;
    }
}

/* SUB SP and ADD SP count words. Only the voluntary frame has a
 * result slot, shared with native_ros_write_wait_result on wakeup. */
enum {
    ROS_RESULT_WORDS = offsetof(native_ros_wait_frame,registers) / sizeof(native_u32)
};
_Static_assert(ROS_RESULT_WORDS == 1 &&
               ROS_ELEMENT_COUNT(((native_ros_wait_frame *)0)->registers) == 4,
               "result then R0 through R3");
_Static_assert(offsetof(native_ros_wait_frame,pc) - offsetof(native_ros_wait_frame,psr)
               == sizeof(native_u32), "RETI consumes status followed by PC");

/* The PSR local sits directly over the caller PC. The call instruction
 * temporarily adds its own return slot. An active switch appends the four
 * registers and the reserved result word to form the 28-byte normal frame.
 *
 * Neither hardware transfer falls through. A task can resume at its caller
 * through RETI. Keep the external int(void) ABI and compile all callers in
 * separate translation units without LTO. The build verifies both transfers,
 * the exact stack layout, and the absence of callers in this unit. */
__attribute__((noinline,section(".c_native_ros_schedule")))
int native_ros_schedule(void)
{
    volatile native_addr32 saved_psr;
    register native_addr32 psr __asm__("r4");
    __asm__ volatile("ld.w %0, %%psr" : "=r"(psr) :: "memory");
    saved_psr=psr;
    register int deferred __asm__("r4")=native_ros_schedule_gate_body();
    if(deferred){
        __asm__ volatile("reti" :: "r"(deferred) : "memory");
        __builtin_unreachable();
    }
    __asm__ volatile("pushn %%r3\nsub %%sp, %0\njp native_ros_schedule_save_context"
        :: "i"(ROS_RESULT_WORDS) : "memory");
    __builtin_unreachable();
}
/* The interrupted frame is live at entry SP. Call the policy routine
 * without a prologue, then jump to the shared restore path. Calling it
 * would put a new return address on top of the live task frame. */
__attribute__((noinline,section(".c_native_ros_schedule_save_context")))
int native_ros_schedule_save_context(void)
{
    native_ros_schedule_save_context_body((native_addr32)__builtin_stack_address());
    __asm__ volatile("jp native_ros_schedule_select" ::: "memory");
    __builtin_unreachable();
}
/* The policy returns either zero or the task pointer tagged with bit 0.
 * Use the historical fall-through order so idle retains its public address.
 * Keep R9 live as the untagged task, R8 as its SP, and R4 as the tag
 * test register. Only the terminal CPU sequence can safely use the new stack.
 * The idle path uses R0 directly, without saving it onto a task stack. */
_Static_assert(ROS_FULL_CONTEXT==1,"CPU restore tag");
__attribute__((noinline,section(".c_native_ros_schedule_select")))
int native_ros_schedule_select(void)
{
    register native_addr32 selected __asm__("r4")=native_ros_schedule_select_body();
    if(__builtin_expect(selected==0,1)){
        __asm__ volatile(
          "ld.w %%r0, %0\nld.w %%psr, %%r0\n"
          ".globl native_ros_schedule_idle\nnative_ros_schedule_idle:\n"
          :: "i"(C33_PSR_IE) : "memory");
        /* With no runnable task, keep the incoming stack untouched and
         * leave interrupts enabled. The scheduler can resume from an IRQ.
         * The linked PC must point at the C loop's sole instruction. */
        for(;;){}
    }
    register volatile native_ros_sync_task *task __asm__("r9")=
        (volatile native_ros_sync_task *)(selected&~(native_addr32)ROS_FULL_CONTEXT);
    register native_addr32 resume_sp __asm__("r8")=task->saved_sp;
    /* Choose the frame while still on the incoming stack. Full contexts
     * restore both accumulators and all task registers in one CPU block.
     * A normal frame begins with the task result. Read it only from the
     * selected stack, after the SP write. The C33 audit requires that
     * load to be the sole instruction before the terminal CPU block. */
    if(selected&ROS_FULL_CONTEXT){
        __asm__ volatile(
          "ld.w %%sp, %0\npopn %%r1\nld.w %%alr, %%r1\n"
          "ld.w %%ahr, %%r0\npopn %%r15\nreti\n"
          :: "r"(resume_sp), "r"(task): "memory");
    }else{
        __asm__ volatile("ld.w %%sp, %0" :: "r"(resume_sp), "r"(task): "memory");
        const volatile native_ros_wait_frame *normal=__builtin_stack_address();
        register native_addr32 result __asm__("r4")=normal->result;
        __asm__ volatile("add %%sp, %0\npopn %%r3\nreti\n"
          :: "i"(ROS_RESULT_WORDS), "r"(result), "r"(resume_sp), "r"(task) : "memory");
    }
    __builtin_unreachable();
}
