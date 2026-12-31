/* SPDX-License-Identifier: Apache-2.0
 * Volatile views shared by normal drivers and the IRAM sleep overlay.
 * Indexes correspond to observed byte positions or halfword registers.
 * A few bus registers are accessed at two widths in the original.
 * Keep the widths distinct, and do not turn atomic bit operations into C
 * read/modify/write expressions. This header defines no external storage. */
#ifndef NATIVE_POWER_REGISTERS_H
#define NATIVE_POWER_REGISTERS_H
#include "native_board_registers.h"

/* Four 8-bit timers. Channel 1 serves the key scanner while awake.
 * IRAM programs a different reload byte on that same channel before SLP.
 * Channel 2 also supplies the baud timer used by the UART driver. */
struct native_timer8_registers {
    unsigned char control, reload, count, reserved;
};
enum {
    C33_T8_RUN_BIT = 0,
    C33_T8_PRESET_BIT = 1,
    C33_T8_RUN = 1u << C33_T8_RUN_BIT,
    C33_T8_PRESET = 1u << C33_T8_PRESET_BIT,
    BBK_SCAN_RELOAD = 0xea,
    BBK_SLEEP_RELOAD = 2,
    BBK_SCAN_IRQ_BIT = 1,
    BBK_SCAN_IRQ = 1u << BBK_SCAN_IRQ_BIT
};
struct native_display_link {
    unsigned short first, second, third, status, fifth;
    unsigned short reserved[3], enable;
};
#define C33_CLOCK_WRITE_KEY C33_TONE_SETUP
#define C33_CLOCK_SLEEP (*(volatile unsigned char *)0x40190u)
#define C33_TIMERS8 (*(volatile struct native_timer8_registers (*)[4])0x40160u)
#define BBK_SCAN_TIMER C33_TIMERS8[1]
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
_Static_assert(sizeof(struct native_timer8_registers)==4 &&
               __builtin_offsetof(struct native_timer8_registers,control)==0 &&
               __builtin_offsetof(struct native_timer8_registers,reload)==1 &&
               __builtin_offsetof(struct native_timer8_registers,count)==2 &&
               sizeof(C33_TIMERS8)==16,"8-bit timer channel layout");
_Static_assert(__builtin_offsetof(struct native_display_link,status)==6 &&
               __builtin_offsetof(struct native_display_link,enable)==16,"display status and enable");
#endif
