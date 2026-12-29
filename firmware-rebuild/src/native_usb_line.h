/* SPDX-License-Identifier: Apache-2.0
 * Controller line sampling in the original task. Poll counts are iteration
 * budgets, not calibrated times. Expiration leaves a sticky RAM latch.
 */
#ifndef NATIVE_USB_LINE_H
#define NATIVE_USB_LINE_H
#include "native_usb_interrupt_sample.h"
#include "native_usb_endpoint_event.h"

enum usb_line_control {
    USB_LINE_BITS = 3,
    USB_LINE_READY = 1,
    USB_LINE_BOTH_HIGH = 3,
    USB_VBUS_SHIFT = 7,
    USB_ATTACH_POLLS = 10000,
    USB_CONNECT_POLLS = 1000,
    USB_CONTROL23_MODE = 3,
    USB_CONTROL23_DETACH = 1,
    USB_CONTROL23_ATTACH = 2,
    USB_CONTROL23_LINK_ENABLE = 0x80,
    USB_CONTROL21_ATTACH = 1,
    USB_CONTROL21_RESUME = 8,
    USB_CONTROL21_SUSPEND = 32,
    USB_CONTROL21_CONNECT = 64,
    USB_CONTROL21_LINK_ENABLE = 128
};
_Static_assert(USB_ATTACH_POLLS-1==9999 && USB_CONNECT_POLLS-1==999,
               "original attachment and connection retry boundaries");
#endif
