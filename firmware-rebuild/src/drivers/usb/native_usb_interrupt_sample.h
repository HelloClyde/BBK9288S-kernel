/* SPDX-License-Identifier: Apache-2.0
 * The controller exposes packed bytes. Each RAM snapshot uses only
 * one byte per 4-byte lane, as does the separate accumulated latch.
 */
#ifndef NATIVE_USB_INTERRUPT_SAMPLE_H
#define NATIVE_USB_INTERRUPT_SAMPLE_H
#include "usb_ram.h"

enum usb_irq_summary {
    USB_IRQ_SETUP_PENDING = 0x01,
    USB_IRQ_EP0 = 0x02,
    USB_IRQ_BUS = 0x10,
    USB_IRQ_TRANSFER = 0x20,
    USB_IRQ_ENDPOINT = 0x40,
    USB_IRQ_DEVICE = 0x80
};
enum usb_irq_device {
    USB_IRQ_ADDRESS_CHANGED = 0x01,
    USB_IRQ_SUSPEND = 0x10,
    USB_IRQ_RESET = 0x20,
    USB_IRQ_DEVICE_MASK_ONCE = 0x40,
    USB_IRQ_CHECK_VBUS = 0x80
};
enum usb_irq_endpoint {
    USB_IRQ_BULK_IN = 1,
    USB_IRQ_BULK_OUT = 2,
    USB_IRQ_INTERRUPT_IN = 4
};
enum usb_irq_bus {
    USB_IRQ_BUS_OUT_DONE = 1,
    USB_IRQ_BUS_IN_DONE = 2,
    USB_IRQ_BUS_CONTROL_COUNT = 0x80
};

/* The last byte has no following pad. The next hardware word is outside
 * this object. Keep byte accesses even when a field is 4-byte aligned. */
#define USB_SAMPLE_AT(name,off) \
    _Static_assert(__builtin_offsetof(UsbLatchedInterrupts,name)==(off) && \
                   sizeof(((UsbLatchedInterrupts *)0)->name)==1, "USB sample " #name)
USB_SAMPLE_AT(summary,0);
USB_SAMPLE_AT(device,4);
USB_SAMPLE_AT(endpoint,8);
USB_SAMPLE_AT(transfer,12);
USB_SAMPLE_AT(bus,16);
USB_SAMPLE_AT(ep0,20);
USB_SAMPLE_AT(data_in,24);
USB_SAMPLE_AT(data_out,28);
USB_SAMPLE_AT(interrupt_in,32);
#undef USB_SAMPLE_AT
_Static_assert(sizeof(UsbLatchedInterrupts)==33,"USB interrupt sample size");
#endif
