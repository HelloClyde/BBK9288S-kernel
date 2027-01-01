/* SPDX-License-Identifier: Apache-2.0
 * Emergency CPU frames with typed C calls to the shared display.
 * R7 is the saved frame on the interrupted stack, before SP is switched.
 * [ALR,AHR,R0..R15,PSR,PC] occupies 80 bytes including hardware words.
 * The compiler takes the current stack address in R7 after both saves.
 * The switch needs R7 live and reserves R6 until the new SP is in place.
 * R6 carries the reason. A normal C CALL returns to BRK and its trailing RET.
 */
#include "native_fault_frame.h"

#define FAULT_ENTRY(n,reason) \
    __attribute__((used,noinline,section(".c_" #n))) void n(void) \
    { \
        __asm__ volatile("pushn %%r15\nld.w %%r0, %%alr\nld.w %%r1, %%ahr\npushn %%r1" ::: "memory"); \
        register const volatile struct NativeFaultFrame *frame __asm__("r7")=__builtin_stack_address(); \
        __asm__ volatile("ext 72\next 0\nld.w %%r0, 0\nld.w %%sp, %%r0" :: "r"(frame) : "r6", "memory"); \
        native_fault_Display(reason,frame); \
        __asm__ volatile("brk" ::: "memory"); \
    }

FAULT_ENTRY(native_fault_DefaultEntry,0)
/* Stock reason 1. No factory vector or ordinary incoming edge is known. */
FAULT_ENTRY(native_fault_Reason1Entry,1)
FAULT_ENTRY(native_fault_BusErrorEntry,3)
FAULT_ENTRY(native_fault_DivZeroEntry,4)

