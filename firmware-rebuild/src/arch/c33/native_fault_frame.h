/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_FAULT_FRAME_H
#define NATIVE_FAULT_FRAME_H

/* Stack grows down. The CPU placed PSR/PC at the top before entry.
 * PUSHN R15 stores GPRs, PUSHN R1 then stores the two accumulators.
 * At the display call R7 still points to the low word on the OLD stack.
 * The interrupted SP is the first address beyond this frame. */
struct NativeFaultFrame {
    unsigned alr, ahr;
    unsigned gpr[16];
    unsigned psr, pc;
};
_Static_assert(sizeof(struct NativeFaultFrame)==80 &&
    _Alignof(struct NativeFaultFrame)==4 &&
    __builtin_offsetof(struct NativeFaultFrame,alr)==0 &&
    __builtin_offsetof(struct NativeFaultFrame,ahr)==4 &&
    __builtin_offsetof(struct NativeFaultFrame,gpr)==8 &&
    __builtin_offsetof(struct NativeFaultFrame,gpr[15])==68 &&
    __builtin_offsetof(struct NativeFaultFrame,psr)==72 &&
    __builtin_offsetof(struct NativeFaultFrame,pc)==76,
    "S1C33 fault entry frame");
extern void native_fault_Display(unsigned reason,
    const volatile struct NativeFaultFrame *frame);
#endif
