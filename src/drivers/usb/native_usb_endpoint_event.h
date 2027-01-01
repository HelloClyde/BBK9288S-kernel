/* SPDX-License-Identifier: Apache-2.0
 * One-byte software events are distinct from the controller status bits.
 * The interrupt decoder writes every asserted case in stock order. The
 * final value is what the endpoint task sees. No queue is implied.
 */
#ifndef NATIVE_USB_ENDPOINT_EVENT_H
#define NATIVE_USB_ENDPOINT_EVENT_H

enum native_usb_endpoint_event {
    USB_EVENT_NONE = 0,
    USB_EVENT_OUT_READY = 1,
    USB_EVENT_OUT_CHECK_HALT = 3,
    USB_EVENT_IN_COMPLETE = 4,
    USB_EVENT_IN_CHECK_HALT = 6,
    USB_EVENT_CONTROL_COUNT = 7,
    USB_EVENT_BULK_IN_COMPLETE = 7,
    USB_EVENT_BULK_OUT_COMPLETE = 8
};

enum native_usb_endpoint_irq_bit {
    USB_IRQ_OUT_CHECK_HALT = 0x01,
    USB_IRQ_IN_CHECK_HALT = 0x02,
    USB_IRQ_OUT_READY = 0x10,
    USB_IRQ_IN_COMPLETE = 0x20
};

/* The next retry beyond this value triggers recovery. The legacy bulk
 * IN path tests its saved value without incrementing it. */
enum { USB_ENDPOINT_RETRY_LIMIT = 2 };

#endif
