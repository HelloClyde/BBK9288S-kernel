/* SPDX-License-Identifier: Apache-2.0
 * Shared interrupt-enable operation for independent boot and USB entry points.
 * C33 uses R0 so that the compiler emits a single PUSHN/POPN pair and uses no
 * other scratch register. The verification pass pins all six instructions.
 * A full PSR write restores the original condition flags after the bit update. */
#ifndef NATIVE_CPU_IE_H
#define NATIVE_CPU_IE_H
/* Some transfers replace the whole PSR and clear its condition flags.
 * An interrupt-enable update alone must preserve the remaining bits. */
#define C33_PSR_CLEARED 0u
#define C33_PSR_IE (1u<<4)
_Static_assert(C33_PSR_CLEARED==0u && C33_PSR_IE==0x10u,"C33 status values");
#define C33_IE_LEAF(name,enable) \
    __attribute__((noinline,section(".c_" #name))) void name(void) { \
        register unsigned psr __asm__("r0"); \
        __asm__ volatile("ld.w %0, %%psr" : "=r"(psr) :: "memory"); \
        psr=(enable) ? psr|C33_PSR_IE : psr&~C33_PSR_IE; \
        __asm__ volatile("ld.w %%psr, %0" :: "r"(psr) : "memory","cc"); \
    }
#endif
