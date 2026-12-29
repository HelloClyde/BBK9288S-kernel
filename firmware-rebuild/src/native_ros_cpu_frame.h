/* SPDX-License-Identifier: Apache-2.0
 * S1C33 ROS frame constants shared by queue, IRQ entry, and IRQ exit.
 * Keep address encodings tied to the named objects in the system profile.
 */
#ifndef NATIVE_ROS_CPU_FRAME_H
#define NATIVE_ROS_CPU_FRAME_H
#include "native_ros_sync.h"
#define ROS_TEXT_I(n) #n
#define ROS_TEXT(n) ROS_TEXT_I(n)
#define ROS_TCB_PSR 68
#define ROS_CPU_HIGH 70
#define ROS_CPU_MID 1656
#define ROS_IRQ_SP_LOW 12
#define ROS_LOCK_LOW 0
#define ROS_CPU_ADDR(low) ((ROS_CPU_HIGH << 19) | (ROS_CPU_MID << 6) | (low))
_Static_assert(ROS_CPU_ADDR(ROS_IRQ_SP_LOW) == 0x02319e0cu, "native_ros_irq_stack");
_Static_assert(ROS_CPU_ADDR(ROS_LOCK_LOW) == 0x02319e00u, "native_cpu_lock_depth");
_Static_assert(offsetof(native_ros_sync_task,saved_psr) == ROS_TCB_PSR, "PSR slot");

/* ent_int pushes AHR/ALR and R0..R14 to the dedicated IRQ stack.
 * The status and return PC stay on the interrupted stack. When a task
 * switch is required the scheduler saves all 16 registers there. */
#include "native_boot_state.h"
typedef struct { native_u32 ahr, alr, registers[15]; } native_ros_irq_frame;
#define ROS_TCB_SP 16
#define ROS_CB_HANDLER 8
#define ROS_IRQ_FRAME_BYTES 68
_Static_assert(offsetof(native_ros_sync_task,saved_sp)==ROS_TCB_SP,"saved SP slot");
_Static_assert(sizeof(native_ros_irq_frame)==ROS_IRQ_FRAME_BYTES,"IRQ scratch");
_Static_assert(offsetof(native_ros_irq_frame,ahr)==0 && offsetof(native_ros_irq_frame,alr)==4,"IRQ accumulators");
_Static_assert(offsetof(native_ros_irq_frame,registers)==offsetof(NativeTaskInitialFrame,registers),"full frame prefix");
_Static_assert(sizeof(native_ros_irq_frame)==offsetof(NativeTaskInitialFrame,registers[15]),"IRQ saves through R14");
#define ROS_IRQ_LOAD(reg,offset) \
    "ext " ROS_TEXT(offset) "\nld.w %%r" ROS_TEXT(reg) ", [%%r1]\n"
#define ROS_IRQ_ASSERT(reg,offset) \
    _Static_assert(offsetof(native_ros_irq_frame,registers[reg])==(offset),"IRQ R" ROS_TEXT(reg))
#define ROS_IRQ_R3 20
ROS_IRQ_ASSERT(3,ROS_IRQ_R3);
#define ROS_IRQ_R5 28
ROS_IRQ_ASSERT(5,ROS_IRQ_R5);
#define ROS_IRQ_R6 32
ROS_IRQ_ASSERT(6,ROS_IRQ_R6);
#define ROS_IRQ_R7 36
ROS_IRQ_ASSERT(7,ROS_IRQ_R7);
#define ROS_IRQ_R8 40
ROS_IRQ_ASSERT(8,ROS_IRQ_R8);
#define ROS_IRQ_R9 44
ROS_IRQ_ASSERT(9,ROS_IRQ_R9);
#define ROS_IRQ_R10 48
ROS_IRQ_ASSERT(10,ROS_IRQ_R10);
#define ROS_IRQ_R11 52
ROS_IRQ_ASSERT(11,ROS_IRQ_R11);
#define ROS_IRQ_R12 56
ROS_IRQ_ASSERT(12,ROS_IRQ_R12);
#define ROS_IRQ_R13 60
ROS_IRQ_ASSERT(13,ROS_IRQ_R13);
#define ROS_IRQ_R14 64
ROS_IRQ_ASSERT(14,ROS_IRQ_R14);

/* Basic asm prints a single percent. The extended form takes a complete
 * register token and is used when explicit operands bind the IRQ stacks. */
#define ROS_CPU_PTR(reg,low) ROS_CPU_PTR_REG("%" #reg,low)
#define ROS_CPU_PTR_REG(reg,low) \
    "ext " ROS_TEXT(ROS_CPU_HIGH) "\next " ROS_TEXT(ROS_CPU_MID) "\n" \
    "ld.w " reg ", " ROS_TEXT(low) "\n"

/* Each side must read the active task independently. Using the symbol
 * first, then the checked physical slot, prevents the C33 compiler from
 * retaining a shared address in R0 across the call (and pushing it).
 * The empty constraints bind R4 and R5 but emit no instructions.
 * Only loads may precede the PSR snapshot because even an address ADD
 * would change the caller's condition flags. The linker and frame audit
 * verify both addresses, both loads and the exact instruction order. */
#include "native_cpu_ie.h"
typedef volatile native_ros_sync_task * volatile *native_ros_task_slot;
#define ROS_CURRENT_TASK_SLOT ((native_ros_task_slot)0x02319df8u)
_Static_assert(sizeof(native_ros_current_task)==4, "current task slot width");
#define ROS_QUEUE_ENTRY(name,args,...) \
    __attribute__((noinline,section(".c_" #name))) native_ros_link *name(__VA_ARGS__) { \
        register native_ros_task_slot slot __asm__("r4")=&native_ros_current_task; \
        __asm__ volatile("" : "+r"(slot)); \
        register volatile native_ros_sync_task *initial __asm__("r4")=*slot; \
        register unsigned psr __asm__("r5"); \
        __asm__ volatile("ld.w %0, %%psr":"=r"(psr):"r"(initial):"memory"); \
        initial->saved_psr=psr; \
        psr&=(0xffffu&~C33_PSR_IE); \
        __asm__ volatile("ld.w %%psr, %0"::"r"(psr):"memory","cc"); \
        native_ros_link *previous=name##_body args; \
        register native_ros_task_slot active __asm__("r5")=ROS_CURRENT_TASK_SLOT; \
        __asm__ volatile("" : "+r"(active)); \
        register volatile native_ros_sync_task *current __asm__("r5")=*active; \
        __asm__ volatile("" : "+r"(current)); \
        psr=current->saved_psr; \
        __asm__ volatile("ld.w %%psr, %0"::"r"(psr):"cc","memory"); \
        return previous; \
    }
#endif
