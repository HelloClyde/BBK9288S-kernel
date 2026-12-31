/* SPDX-License-Identifier: Apache-2.0
 * The wake IRQ, playback and the power menu observe the same six
 * active-low lines. Keep the K5D and P0D byte reads in that order.
 */
#ifndef NATIVE_KEY_SCAN_HW_H
#define NATIVE_KEY_SCAN_HW_H
#include "native_power_registers.h"

enum {
    BBK_SCAN_LINES = 6,
    BBK_SCAN_RELEASED = (1u << BBK_SCAN_LINES) - 1u,
    BBK_SCAN_K5D = 0x0f,
    BBK_SCAN_P0D = 0x30,
    BBK_SCAN_HOLD_LINE = 1u << 4,
    BBK_SCAN_HOLD_TICKS = 100,
    /* The three wake vectors share a handler. Bank 7 also contains
     * other sources. Preserve each original read/modify/write cycle. */
    BBK_WAKE_BANK0_BIT = 4,
    BBK_WAKE_BANK0 = 1u << BBK_WAKE_BANK0_BIT,
    BBK_WAKE_BANK7 = (1u << 2) | (1u << 3)
};
_Static_assert((BBK_SCAN_K5D | BBK_SCAN_P0D)==BBK_SCAN_RELEASED &&
               !(BBK_SCAN_K5D & BBK_SCAN_P0D),"key input lines");

static __attribute__((always_inline)) inline unsigned read_keys(void)
{
    unsigned low=C33_PORTS.select[1]&BBK_SCAN_K5D;
    return low | (C33_PORTS.pins[1]&BBK_SCAN_P0D);
}
#endif
