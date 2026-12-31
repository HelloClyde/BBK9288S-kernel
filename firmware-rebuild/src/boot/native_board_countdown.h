/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_BOARD_COUNTDOWN_H
#define NATIVE_BOARD_COUNTDOWN_H
#include "native_boot_io.h"
#include "native_settings_record.h"

/* Both input IRQs reload all three live counts before clearing their
 * events. Do not clear the separate periodic/audio event. Boot and the
 * USB-active minute interrupt interleave count and event writes instead. */
static __attribute__((always_inline)) inline void native_board_ResetInactivity(void)
{
    BBK_BOARD_AT.auto_power.remaining=native_settings_Record.auto_power;
    BBK_BOARD_AT.standby.remaining=native_settings_Record.auto_backlight;
    BBK_BOARD_AT.backlight.remaining=native_settings_Record.backlight;
    BBK_BOARD_AT.auto_power.pending=0;
    BBK_BOARD_AT.standby.pending=0;
    BBK_BOARD_AT.backlight.pending=0;
}
#endif
