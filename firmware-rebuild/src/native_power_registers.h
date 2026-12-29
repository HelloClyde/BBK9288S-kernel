/* SPDX-License-Identifier: Apache-2.0
 * Volatile views shared by normal drivers and the IRAM sleep overlay.
 * Indexes correspond to observed byte positions or halfword registers.
 * A few bus registers are accessed at two widths in the original.
 * Keep the widths distinct, and do not turn atomic bit operations into C
 * read/modify/write expressions. This header defines no external storage. */
#ifndef NATIVE_POWER_REGISTERS_H
#define NATIVE_POWER_REGISTERS_H
#include "native_board_registers.h"

struct native_low_power_io {
    unsigned char control, reserved[3], period, mode;
};
struct native_display_link {
    unsigned short first, second, third, status, fifth;
    unsigned short reserved[3], enable;
};
#define C33_CLOCK_WRITE_KEY C33_TONE_SETUP
#define C33_CLOCK_SLEEP (*(volatile unsigned char *)0x40190u)
#define C33_POWER_TIMER (*(volatile struct native_low_power_io *)0x40160u)
#define C33_CLOCK_CHANNELS ((volatile unsigned char *)0x40160u)
#define C33_ADC_RESULT (*(volatile unsigned short *)0x40240u)
#define C33_IRQ_AUXILIARY ((volatile unsigned char *)0x402a0u)
#define C33_BUS_BYTES ((volatile unsigned char *)0x48120u)
#define C33_BUS_WORDS ((volatile unsigned short *)0x48120u)
#define C33_VECTOR_TABLE_BASE (*(volatile unsigned *)0x48134u)
#define C33_COPY_DMA_BASE 0x48230u
#define BBK_IO_LATCHES ((volatile unsigned char *)0x300020u)
#define BBK_IO_SELECTORS ((volatile unsigned char *)0x300040u)
#define BBK_IO_AUXILIARY ((volatile unsigned char *)0x300100u)
#define BBK_BOARD_POWER ((volatile unsigned char *)0x300f00u)
#define BBK_RAIL_CONTROL ((volatile unsigned char *)0x300f20u)
#define BBK_RAIL_OUTPUT ((volatile unsigned char *)0x300f40u)
#define BBK_RAIL_LEVELS ((volatile unsigned char *)0x300f60u)
#define BBK_DISPLAY_POWER ((volatile unsigned short *)0x390000u)
#define BBK_DISPLAY_LINK (*(volatile struct native_display_link *)0x3a0200u)
_Static_assert(__builtin_offsetof(struct native_low_power_io,period)==4 &&
               __builtin_offsetof(struct native_low_power_io,mode)==5,"timer byte positions");
_Static_assert(__builtin_offsetof(struct native_display_link,status)==6 &&
               __builtin_offsetof(struct native_display_link,enable)==16,"display status and enable");
#endif
