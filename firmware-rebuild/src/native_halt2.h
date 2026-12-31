/* SPDX-License-Identifier: Apache-2.0
 * Shared by the ROM sleep routine and the 96-byte IRAM idle routine.
 * Polling is deliberately separate. Each routine owns a different counter.
 */
#ifndef NATIVE_HALT2_H
#define NATIVE_HALT2_H
#include "native_power_registers.h"

enum {
    HALT2_CONTROL_OFFSET = C33_REG_ADDR(C33_CLOCK_WRITE_KEY)-C33_REG_ADDR(C33_CLOCK_SLEEP)
};
_Static_assert(HALT2_CONTROL_OFFSET==14, "sleep control relative to clock key");

static __attribute__((always_inline)) inline void native_request_halt2(void)
{
    unsigned key=C33_REG_ADDR(C33_CLOCK_WRITE_KEY);
    *(volatile unsigned char *)key=0x96u;
    /* Keep the address live across the volatile key write. The single
     * subtraction uses that register, including in the IRAM copy. */
    __asm__ volatile("" : "+r"(key) :: "memory");
    unsigned control=key-HALT2_CONTROL_OFFSET;
    /* Set the sleep bit atomically. All three wake-up slots must remain
     * adjacent to HALT without a call, stack access or literal load. */
    __asm__ volatile("bset [%0], 3\nhalt\nnop\nnop\nnop"
                     :: "r"(control) : "cc","memory");
}
#endif
