/* SPDX-License-Identifier: Apache-2.0
 * events is consumed by the task after IRQ decoding. flags is also
 * shared with the control request dispatcher on endpoint zero.
 */
#ifndef NATIVE_USB_DEVICE_FLAGS_H
#define NATIVE_USB_DEVICE_FLAGS_H
#include "native_usb_bot_flags.h"

enum native_usb_device_events {
    USB_DEVICE_NEEDS_CONNECT = 0x01,
    USB_DEVICE_VBUS_LOST = 0x02,
    USB_DEVICE_BUS_RESET = 0x04,
    USB_DEVICE_SUSPEND = 0x08
};

enum native_usb_control_flags {
    USB_EP0_SETUP_PENDING = 0x01,
    USB_EP0_RESET_COMPLETE = 0x02,
    USB_EP0_APPLY_ADDRESS = 0x04,
    USB_EP0_APPLY_TEST_MODE = 0x08,
    USB_EP0_USE_DESCRIPTOR = 0x10,
    USB_EP0_SIGNAL_RESUME = 0x40,
    USB_EP0_REMOTE_WAKE_SHIFT = 7,
    USB_EP0_REMOTE_WAKE = 1 << USB_EP0_REMOTE_WAKE_SHIFT
};

/* The control pipe clears these two bits together when it arms IN. */
_Static_assert(USB_CLEAR_BITS8(USB_EP0_SETUP_PENDING | USB_EP0_RESET_COMPLETE)==0xfc,
               "control byte mask");
#endif
