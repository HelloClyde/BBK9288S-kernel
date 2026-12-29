/* SPDX-License-Identifier: Apache-2.0
 * Masks for byte-wide endpoint and FIFO port accesses. The interrupt
 * latch and mask registers use the same endpoint bit positions. Keep
 * each read-modify-write separate, including clears before an enable.
 */
#ifndef NATIVE_USB_ENDPOINT_BITS_H
#define NATIVE_USB_ENDPOINT_BITS_H
#include "native_usb_bot_flags.h"
#include "native_usb_endpoint_event.h"

/* Names follow the controller operations in the factory driver. Retry
 * flags describe the paths that consume them, not a particular bus fault. */
enum native_usb_transfer_irq {
    USB_IRQ_OUT_RETRY = 0x04,
    USB_IRQ_IN_RETRY = 0x08,
    USB_IRQ_ACK_ALL = 0xff
};
enum native_usb_endpoint_control {
    USB_EP_HALT = 0x01,
    USB_EP_HOLD = 0x02,
    USB_EP_RESTART = 0x04,
    USB_EP_IN_COMMIT = 0x40
};
enum native_usb_endpoint_address {
    USB_EP_ENABLE = 0x20
};
enum native_usb_pipe_mask {
    USB_PIPE_BULK_IN_BIT = 0x01,
    USB_PIPE_BULK_OUT_BIT = 0x02,
    USB_PIPE_INTERRUPT_IN_BIT = 0x04
};
enum native_usb_fifo_control {
    USB_FIFO_READ = 0x01,
    USB_FIFO_WRITE = 0x02
};
enum native_usb_ep0_command {
    USB_EP0_DESCRIPTOR_START = 0x01,
    USB_EP0_DIRECTION_IN = 0x80
};
enum native_usb_sequence {
    USB_SEQUENCE_CONTROL = 0x01,
    USB_SEQUENCE_CONFIGURE = 0x20,
    USB_SEQUENCE_RECOVER = 0x40
};
enum native_usb_address_field {
    USB_ADDRESS_MASK = 0x7f,
    USB_ADDRESS_ENABLE = 0x80
};
_Static_assert((USB_IRQ_OUT_CHECK_HALT | USB_IRQ_IN_CHECK_HALT |
                USB_IRQ_OUT_RETRY | USB_IRQ_IN_RETRY |
                USB_IRQ_OUT_READY | USB_IRQ_IN_COMPLETE) == 0x3f,
               "transfer IRQ assignments");
_Static_assert(USB_CLEAR_BITS8(USB_EP_HALT) == 0xfe &&
               USB_CLEAR_BITS8(USB_EP_HOLD) == 0xfd &&
               USB_CLEAR_BITS8(USB_EP_ENABLE) == 0xdf,
               "single-byte endpoint clears");
#endif
