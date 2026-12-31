/* SPDX-License-Identifier: Apache-2.0
 * RT_GUI offsets 0x740 and 0x748. TickGetCount (0x744) is already
 * supplied by native_gui_boot_ReadMarker at 0205E89A. The 0205E87E
 * interrupt entry retains its original register save and RETI. */
#include "native_board_registers.h"
#include "native_service_ram.h"
#include "native_gui_boot.h"
#include "physical_read_cpu.h"

#define TICK_COUNT native_gui_TickCount
#define TICK_IRQ_FLAG C33_REG_ADDR(C33_INTERRUPT.flags[4])
#define TICK_IRQ_ENABLE C33_REG_ADDR(C33_INTERRUPT.enable[4])
#define TICK_CTRL C33_REG_ADDR(C33_TIMERS[5].control)
#define TICK_CLOCK C33_CLOCKS[12]
_Static_assert(sizeof(unsigned long)==4 && sizeof(unsigned)==4,"C33 timer result ABI");

BOOT_FN(native_gui_TickTimerOpen)
void native_gui_TickTimerOpen(void)
{
    TICK_CLOCK=0;
    BOOT_B(TICK_CTRL)=2;
    C33_INTERRUPT.priority[8]&=0x0f;
    C33_INTERRUPT.priority[8]|=0x60;
    C33_TIMERS[5].first=0xffff;
    C33_TIMERS[5].second=0x12c0;
    /* The factory acknowledges the pair by a byte read/OR/write here.
     * The single-bit enable and close operations must stay atomic. */
    BOOT_B(TICK_IRQ_FLAG)|=0xc0;
    physical_atomic_set(TICK_IRQ_ENABLE,6);
    C33_INTERRUPT.route[2]&=0xc0;
    C33_INTERRUPT.route[5]&=0xc0;
    TICK_CLOCK=8;
    BOOT_B(TICK_CTRL)=2;
    physical_atomic_set(TICK_CTRL,0);
    TICK_COUNT=0;
}

BOOT_FN(native_gui_TickTimerClose)
unsigned long native_gui_TickTimerClose(void)
{
    physical_atomic_set(TICK_IRQ_FLAG,6);
    physical_atomic_clear(TICK_CTRL,0);
    return TICK_COUNT;
}

__attribute__((used,aligned(4),section(".bss.native_gui_TickCount")))
__typeof__(native_gui_TickCount) native_gui_TickCount;
_Static_assert(sizeof(native_gui_TickCount)==4,"gui_TickCount extent");
