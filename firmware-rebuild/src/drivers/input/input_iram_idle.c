/* SPDX-License-Identifier: Apache-2.0
 * ROM 02001b9c..02001bfc -> internal RAM 0014..0074.
 * The absolute addressing base is initialized in this leaf. No stack
 * access, literal pool or external data during the sleep request. */
#include "native_halt2.h"
#include "native_iram_stages.h"

enum {
    IDLE_POLLS = BBK_BOOT_RUN + offsetof(struct BbkBootStage,idle_counter)
};
_Static_assert(IDLE_POLLS==0x10u &&
               IDLE_POLLS+sizeof(unsigned)==BBK_BOOT_RUN+offsetof(struct BbkBootStage,idle_service),
               "IRAM poll word immediately precedes idle entry");
#define STATUS BBK_DISPLAY_LINK.status

/* RAM destination of the four-byte bootstrap copy. The ROM source
 * remains a separate, read-only template in iram_initial.c. */
extern volatile unsigned native_boot_idle_counter;

__attribute__((used,noinline,section(".c_native_input_EnterIdleHalt2")))
void native_input_EnterIdleHalt2(void)
{
    STATUS|=0x80u;
    /* Only this translation unit uses C33 absolute data references.
     * They use R8 as a zero base. Initialize it here, after the display
     * write, even when the caller leaves a nonzero value in R8.
     * The empty constraints generate no instructions. The first stops
     * early placement and the second pins the C zero to R8. */
    __asm__ volatile("" ::: "r8","memory");
    register unsigned zero __asm__("r8")=0;
    __asm__ volatile("" : "+r"(zero) :: "memory");
    native_boot_idle_counter=zero;
    if (!(STATUS&0x200u)) {
        unsigned mask=0x200u;
        int limit=49;
        /* Empty constraints keep these operands in registers and keep
         * Clang from hoisting a second copy of the timeout computation.
         * Each full polling iteration takes eight instruction words. */
        __asm__ volatile("" : "+r"(mask),"+r"(limit));
        unsigned count=native_boot_idle_counter;
        /* One setup slot before the 0x44 loop, outside its back edge. */
        __asm__ volatile("nop" ::: "memory");
        do {
            ++count;
            __asm__ volatile("" : "+r"(count));
            if ((int)count>limit) break;
        } while (!(STATUS&mask));
        native_boot_idle_counter=count;
    }

    /* BSET at 0x68, HALT at 0x6a, three wake slots through 0x70. */
    native_request_halt2();
}
