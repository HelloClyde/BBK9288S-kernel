/* SPDX-License-Identifier: Apache-2.0
 * Launcher-local timer control entries. The three originals have identical
 * bytes to the system copies at 0200845a, 02008476 and 02008492. Keep the
 * distinct addresses and avoid adding an intervening call or stack frame. */
#include "native_board_registers.h"
#include "native_gui_boot.h"
#include "physical_read_cpu.h"

BOOT_FN(native_launcher_timer_Start40178)
void native_launcher_timer_Start40178(void)
{
    C33_INTERRUPT.flags[8]=2;
    physical_atomic_set(C33_REG_ADDR(C33_LAUNCHER_TIMER[0]),1);
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.enable[8]),1);
    physical_atomic_set(C33_REG_ADDR(C33_LAUNCHER_TIMER[0]),0);
}

BOOT_FN(native_launcher_timer_Stop40178)
void native_launcher_timer_Stop40178(void)
{
    physical_atomic_clear(C33_REG_ADDR(C33_INTERRUPT.enable[8]),1);
    physical_atomic_clear(C33_REG_ADDR(C33_LAUNCHER_TIMER[0]),0);
    C33_INTERRUPT.flags[8]=2;
    physical_atomic_set(C33_REG_ADDR(C33_LAUNCHER_TIMER[0]),1);
}

BOOT_FN(native_launcher_timer_Setup40178)
void native_launcher_timer_Setup40178(void)
{
    physical_atomic_clear(C33_REG_ADDR(C33_INTERRUPT.enable[8]),1);
    physical_atomic_clear(C33_REG_ADDR(C33_LAUNCHER_TIMER[0]),0);
    physical_atomic_clear(C33_REG_ADDR(C33_CLOCKS[5]),7);
    C33_CLOCKS[5]|=0x70;
    physical_atomic_set(C33_REG_ADDR(C33_CLOCKS[5]),7);
    C33_LAUNCHER_TIMER[1]=255;
    physical_atomic_set(C33_REG_ADDR(C33_LAUNCHER_TIMER[0]),1);
    physical_atomic_clear(C33_REG_ADDR(C33_INTERRUPT.route[11]),1);
    C33_INTERRUPT.priority[9]&=0xf8;
    C33_INTERRUPT.priority[9]|=6;
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[8]),1);
}

