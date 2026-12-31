/* SPDX-License-Identifier: Apache-2.0
 * Two copies of this timer in the stock ROM (0200845a and 0203f7a8).
 * Keep both sets of entry points. Only their register protocol is shared.
 */
#ifndef NATIVE_LAUNCHER_TIMER_H
#define NATIVE_LAUNCHER_TIMER_H
#include "native_board_registers.h"
#include "physical_read_cpu.h"

/* Only bytes 0 and 1 of this timer are used here. Do not infer a channel
 * count or stride from the separate timer bank at 0x40160. */
struct native_launcher_timer_port {
    unsigned char control, reload;
};
_Static_assert(sizeof(struct native_launcher_timer_port)==2 &&
               __builtin_offsetof(struct native_launcher_timer_port,control)==0 &&
               __builtin_offsetof(struct native_launcher_timer_port,reload)==1,
               "launcher timer byte registers");

#define LAUNCH_TIMER (*(volatile struct native_launcher_timer_port *)C33_LAUNCHER_TIMER)
#define LAUNCH_CLOCK C33_CLOCKS[5]
#define LAUNCH_ENABLE C33_INTERRUPT.enable[8]
#define LAUNCH_FLAGS C33_INTERRUPT.flags[8]
#define LAUNCH_ROUTE C33_INTERRUPT.route[11]
#define LAUNCH_PRIORITY C33_INTERRUPT.priority[9]

enum {
    LAUNCH_RUN_BIT = 0,
    LAUNCH_PRESET_BIT = 1,
    LAUNCH_IRQ_BIT = 1,
    LAUNCH_IRQ_MASK = 1u << LAUNCH_IRQ_BIT,
    LAUNCH_CLOCK_GATE_BIT = 7,
    LAUNCH_CLOCK_SELECT = 0x70,
    LAUNCH_RELOAD = 0xff,
    LAUNCH_ROUTE_BIT = 1,
    LAUNCH_PRIORITY_MASK = 7,
    LAUNCH_PRIORITY_LEVEL = 6
};

static __attribute__((always_inline)) inline void launcher_timer_start(void)
{
    LAUNCH_FLAGS=LAUNCH_IRQ_MASK;
    physical_atomic_set(C33_REG_ADDR(LAUNCH_TIMER.control),LAUNCH_PRESET_BIT);
    physical_atomic_set(C33_REG_ADDR(LAUNCH_ENABLE),LAUNCH_IRQ_BIT);
    physical_atomic_set(C33_REG_ADDR(LAUNCH_TIMER.control),LAUNCH_RUN_BIT);
}

static __attribute__((always_inline)) inline void launcher_timer_disable(void)
{
    physical_atomic_clear(C33_REG_ADDR(LAUNCH_ENABLE),LAUNCH_IRQ_BIT);
    physical_atomic_clear(C33_REG_ADDR(LAUNCH_TIMER.control),LAUNCH_RUN_BIT);
}

static __attribute__((always_inline)) inline void launcher_timer_stop(void)
{
    launcher_timer_disable();
    LAUNCH_FLAGS=LAUNCH_IRQ_MASK;
    physical_atomic_set(C33_REG_ADDR(LAUNCH_TIMER.control),LAUNCH_PRESET_BIT);
}

static __attribute__((always_inline)) inline void launcher_timer_setup(void)
{
    launcher_timer_disable();
    physical_atomic_clear(C33_REG_ADDR(LAUNCH_CLOCK),LAUNCH_CLOCK_GATE_BIT);
    LAUNCH_CLOCK|=LAUNCH_CLOCK_SELECT;
    physical_atomic_set(C33_REG_ADDR(LAUNCH_CLOCK),LAUNCH_CLOCK_GATE_BIT);
    LAUNCH_TIMER.reload=LAUNCH_RELOAD;
    physical_atomic_set(C33_REG_ADDR(LAUNCH_TIMER.control),LAUNCH_PRESET_BIT);
    physical_atomic_clear(C33_REG_ADDR(LAUNCH_ROUTE),LAUNCH_ROUTE_BIT);
    /* Two independent byte updates. Re-read priority after clearing it.
     * Setup acknowledges with BSET. Start and stop use full byte writes. */
    LAUNCH_PRIORITY&=(unsigned char)~LAUNCH_PRIORITY_MASK;
    LAUNCH_PRIORITY|=LAUNCH_PRIORITY_LEVEL;
    physical_atomic_set(C33_REG_ADDR(LAUNCH_FLAGS),LAUNCH_IRQ_BIT);
}
#endif
