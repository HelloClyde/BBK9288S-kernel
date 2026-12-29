/* SPDX-License-Identifier: Apache-2.0
 * ROM 02001b9c..02001bfc -> internal RAM 0014..0074.
 * R15 is the C33 zero base. No external data, literal pool or stack
 * reference may occur while the sleep request is outstanding. */
#include "native_power_registers.h"
#define STATUS BBK_DISPLAY_LINK.status
enum {
    IDLE_CONTROL_OFFSET = C33_REG_ADDR(C33_CLOCK_WRITE_KEY)-C33_REG_ADDR(C33_CLOCK_SLEEP)
};
_Static_assert(IDLE_CONTROL_OFFSET==14, "sleep control relative to clock key");

/* Preserve the physical word access form for 0x10, the four bytes just
 * before this entry, including the two EXT prefixes. This keeps the
 * complete low-memory leaf in 96 bytes and its HALT at exactly 0x6a. */
static __attribute__((always_inline)) inline void store_polls(unsigned count)
{
    __asm__ volatile("ext 0\next 16\nld.w [%%r15], %0" ::"r"(count):"memory");
}
static __attribute__((always_inline)) inline unsigned read_polls(void)
{
    unsigned count;
    __asm__ volatile("ext 0\next 16\nld.w %0, [%%r15]" : "=r"(count)::"memory");
    return count;
}

__attribute__((used,noinline,section(".c_native_input_EnterIdleHalt2")))
void native_input_EnterIdleHalt2(void)
{
    STATUS|=0x80u;
    store_polls(0);
    if (!(STATUS&0x200u)) {
        unsigned mask=0x200u;
        int limit=49;
        /* Empty constraints keep these operands in registers and keep
         * Clang from hoisting a second copy of the timeout computation.
         * Each full polling iteration takes eight instruction words. */
        __asm__ volatile("" : "+r"(mask),"+r"(limit));
        unsigned count=read_polls();
        /* One setup slot before the 0x44 loop, outside its back edge. */
        __asm__ volatile("nop" ::: "memory");
        do {
            ++count;
            __asm__ volatile("" : "+r"(count));
            if ((int)count>limit) break;
        } while (!(STATUS&mask));
        store_polls(count);
    }

    /* Fixed key write, one address adjustment and atomic BSET at 0x68.
     * No read of the caller stack before returning through the three
     * post-wake NOPs at 0x6c, 0x6e and 0x70. */
    unsigned key=C33_REG_ADDR(C33_CLOCK_WRITE_KEY);
    *(volatile unsigned char *)key=0x96u;
    __asm__ volatile("" : "+r"(key));
    key -= IDLE_CONTROL_OFFSET;
    __asm__ volatile("bset [%0], 3\nhalt\nnop\nnop\nnop"
                     :"+r"(key)::"cc","memory");
}
