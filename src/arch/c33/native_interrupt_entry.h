/* SPDX-License-Identifier: Apache-2.0
 * Hardware interrupt entry points, S1C33. Each C handler is a typed
 * void(void) function. This header only describes CPU frame transitions.
 */
#ifndef NATIVE_INTERRUPT_ENTRY_H
#define NATIVE_INTERRUPT_ENTRY_H
#define C33_IRQ_BODY(name) __attribute__((used,noinline,section(".c_body_" #name)))
#define C33_IRQ_ENTRY(name) __attribute__((used,noinline,section(".c_" #name))) void name(void)
#define C33_IRQ_CHECK(handler) \
    _Static_assert(__builtin_types_compatible_p(__typeof__(&(handler)), void (*)(void)), \
                   "wrong C33 IRQ handler type: " #handler)

/* A hardware vector enters without an ordinary C call frame. The first
 * CALL must transfer directly to ent_int before any GPR or SP change.
 * ret_int consumes its own CALL PC and returns through the saved PSR/PC.
 * Disable tail calls to keep its CALL and the final, unreachable RET.
 * Both vector audits require the exact three CALLs and RET after linking.
 * The ROS entry and exit routines still own the CPU save and restore. */
extern void native_ros_ent_int(void);
extern void native_ros_ret_int(void);
#define C33_ROS_IRQ(name) \
    C33_IRQ_CHECK(name##_body); \
    __attribute__((used,noinline,disable_tail_calls,section(".c_" #name))) \
    void name(void) { \
        native_ros_ent_int(); \
        name##_body(); \
        native_ros_ret_int(); \
    }

/* Save only R10/R11, as permitted by the audited leaf bodies. With
 * the pinned compiler the last local is at SP+0. Check both stores
 * and both loads in the linked image. The empty constraints capture
 * the live pair at entry and restore it at the terminal transfer.
 * CALL consumes one extra word. ADD SP and RETI must stay together. */
#define C33_LEAF_IRQ(name) \
    C33_IRQ_CHECK(name##_body); \
    C33_IRQ_ENTRY(name) { \
        volatile unsigned slot11, slot10; \
        register unsigned r10 __asm__("r10"); \
        register unsigned r11 __asm__("r11"); \
        __asm__ volatile("" : "=r"(r10), "=r"(r11) :: "memory"); \
        slot10=r10; \
        slot11=r11; \
        name##_body(); \
        r11=slot11; \
        r10=slot10; \
        __asm__ volatile("add %%sp, 2\nreti" :: "r"(r10), "r"(r11) : "memory"); \
        __builtin_unreachable(); \
    }

/* Key tone and the RTC minute handler push through R14. The USB and
 * pen frames also save R15, with a different accumulator restore order. */
#define C33_TIMER_IRQ(name) \
    C33_IRQ_CHECK(name##_body); \
    C33_IRQ_ENTRY(name) { \
        __asm__ volatile("pushn %%r14\nld.w %%r0, %%alr\nld.w %%r1, %%ahr\npushn %%r1" ::: "memory"); \
        name##_body(); \
        __asm__ volatile("popn %%r1\nld.w %%alr, %%r0\nld.w %%ahr, %%r1\npopn %%r14\nreti" ::: "memory"); \
        __builtin_unreachable(); \
    }
#define C33_FULL_FRAME(handler) \
    "pushn %r15\nld.w %r0, %alr\nld.w %r1, %ahr\npushn %r1\n" \
    "call " #handler "\npopn %r1\nld.w %ahr, %r1\n" \
    "ld.w %alr, %r0\npopn %r15\nreti\n"
#endif
