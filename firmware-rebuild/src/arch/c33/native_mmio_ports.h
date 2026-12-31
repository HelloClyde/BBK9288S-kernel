/* SPDX-License-Identifier: Apache-2.0
 * Hardware byte registers have physical addresses, no RAM storage and no
 * initializer. The linker reads these definitions through mmio_ports.py.
 */
#ifndef NATIVE_MMIO_PORTS_H
#define NATIVE_MMIO_PORTS_H
#include "native_usb_ports.h"

#define BBK_BACKLIGHT_PORT_ADDRESS 0x000402d9u
#define BBK_USB_PORTS_ADDRESS      0x01000000u

/* Bit 3 selects light off when high. Never disturb the other outputs. */
enum { BBK_LIGHT_OFF_BIT = 3, BBK_LIGHT_OFF_MASK = 1u << BBK_LIGHT_OFF_BIT };
extern volatile unsigned char native_backlight_port;
extern volatile struct UsbPortBytes native_usb_ports;
_Static_assert(sizeof(native_backlight_port) == 1 &&
               sizeof(native_usb_ports) == 160, "MMIO byte spans");
_Static_assert(__alignof__(struct UsbPortBytes) == 1, "USB register packing");

/* Check the direct byte-lane view used by the other USB drivers too. */
#define CHECK_USB_PORT(field) \
    _Static_assert((unsigned long)&USB_IO(field) == BBK_USB_PORTS_ADDRESS + \
                   __builtin_offsetof(struct UsbPortBytes,field) && \
                   sizeof(native_usb_ports.field) == 1, #field)
CHECK_USB_PORT(sequence);
CHECK_USB_PORT(setup.request_type);
CHECK_USB_PORT(setup.value_low);
CHECK_USB_PORT(setup.value_high);
CHECK_USB_PORT(setup.index_low);
CHECK_USB_PORT(setup.index_high);
CHECK_USB_PORT(setup.length_low);
CHECK_USB_PORT(setup.length_high);
#undef CHECK_USB_PORT
#endif
