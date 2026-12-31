/* SPDX-License-Identifier: Apache-2.0
 * Launcher-local timer control entries. The three originals have identical
 * bytes to the system copies at 0200845a, 02008476 and 02008492. Keep the
 * distinct addresses and avoid adding an intervening call or stack frame. */
#include "native_gui_boot.h"
#include "native_launcher_timer.h"

BOOT_FN(native_launcher_timer_Start40178)
void native_launcher_timer_Start40178(void)
{
    launcher_timer_start();
}

BOOT_FN(native_launcher_timer_Stop40178)
void native_launcher_timer_Stop40178(void)
{
    launcher_timer_stop();
}

BOOT_FN(native_launcher_timer_Setup40178)
void native_launcher_timer_Setup40178(void)
{
    launcher_timer_setup();
}

