/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_USB_RAIL_H
#define NATIVE_USB_RAIL_H
#include "native_board_registers.h"
#include "native_power_registers.h"

/* Board byte writes are individually unlocked. The delay counts volatile
 * iterations. It is not a millisecond interval. */
enum native_usb_rail_value {
    USB_RAIL_UNLOCK = 0x96,
    USB_RAIL_ATTACH = 0x17,
    USB_RAIL_TRANSIENT = 0x37,
    USB_RAIL_SETTLED = 0x27,
    USB_RAIL_DELAY_STEPS = 16
};
static inline __attribute__((always_inline))
void usb_write_rail(unsigned char value)
{
    BBK_LCD_CONFIG.unlock = USB_RAIL_UNLOCK;
    BBK_RAIL_CONTROL[0] = value;
}

#endif
