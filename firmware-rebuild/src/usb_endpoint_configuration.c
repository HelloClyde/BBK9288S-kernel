/* SPDX-License-Identifier: Apache-2.0
 * The active alternate uses two bulk endpoints. CBI additionally enables
 * interrupt IN. Every write below is a separate controller transaction.
 */
#include "native_usb_endpoint_bits.h"
#include "native_usb_states.h"
#include "usb_control_abi.h"

enum usb_endpoint_slot {
    BULK_IN = 0,
    BULK_OUT = 1,
    INTERRUPT_IN = 2
};

/* The first two lengths are fetched before either address is installed.
 * Reading the high byte first and reloading the controller length field
 * for both writes are part of the original driver sequence. */
static inline __attribute__((always_inline))
void usb_read_packet_size(const u8 *records, u32 slot)
{
    u32 high = USB_EP_BYTE(records, slot, packet_high);
    u32 low = USB_EP_BYTE(records, slot, packet_low);
    USB_DEVICE.ep_length[slot] = low + (high << 8);
}

static inline __attribute__((always_inline))
void usb_install_endpoint(const u8 *records, u32 slot)
{
    u32 address = USB_EP_BYTE(records, slot, address);
    USB_DEVICE.endpoint_address[slot] = address;
    USB_IO(endpoint[slot].address) = address;
    USB_IO(endpoint[slot].size_high) = USB_DEVICE.ep_length[slot] >> 8;
    USB_IO(endpoint[slot].size_low) = USB_LOW_BYTE(ep_length[slot]);
}

/* Bits 7 and 5 of endpoint control and bit 6 of its mask have no
 * separate consumer in the recovered startup path. Preserve the original
 * read-modify-write sequence, including both individual bit clears. */
enum usb_endpoint_startup_bits {
    USB_EP_CONTROL_BIT7 = 0x80,
    USB_EP_CONTROL_BIT5 = 0x20,
    USB_EP_MASK_BIT6 = 0x40
};
static inline __attribute__((always_inline))
void usb_restart_endpoint(volatile u8 *control, int hold)
{
    if (hold) *control |= USB_EP_HOLD;
    else *control &= USB_CLEAR_BITS8(USB_EP_HOLD);
    *control &= USB_CLEAR_BITS8(USB_EP_HALT);
    *control &= USB_CLEAR_BITS8(USB_EP_IN_COMMIT);
    *control &= USB_CLEAR_BITS8(USB_EP_CONTROL_BIT7);
    *control &= USB_CLEAR_BITS8(USB_EP_CONTROL_BIT5);
    *control |= USB_EP_RESTART;
}

/* A disabled interrupt endpoint keeps its pending status. The bulk
 * endpoints enable opposite halt checks. Only CBI needs IN completion.
 * Never merge successive mask updates, even those that clear bits. */
static inline __attribute__((always_inline))
void usb_set_endpoint_mask(u32 slot, int enabled)
{
    volatile u8 *mask = &USB_IO(mask.data[slot]);
    /* Only active IN slots acknowledge pending status during setup. */
    if (enabled && slot != BULK_OUT) USB_IO(irq.data[slot]) = USB_IRQ_ACK_ALL;
    *mask &= USB_CLEAR_BITS8(USB_EP_MASK_BIT6);
    if (enabled && slot == INTERRUPT_IN) *mask |= USB_IRQ_IN_COMPLETE;
    else *mask &= USB_CLEAR_BITS8(USB_IRQ_IN_COMPLETE);
    *mask &= USB_CLEAR_BITS8(USB_IRQ_OUT_READY);
    *mask &= USB_CLEAR_BITS8(USB_IRQ_IN_RETRY);
    *mask &= USB_CLEAR_BITS8(USB_IRQ_OUT_RETRY);
    if (enabled && slot != BULK_OUT) *mask |= USB_IRQ_IN_CHECK_HALT;
    else *mask &= USB_CLEAR_BITS8(USB_IRQ_IN_CHECK_HALT);
    if (slot == BULK_OUT) *mask |= USB_IRQ_OUT_CHECK_HALT;
    else *mask &= USB_CLEAR_BITS8(USB_IRQ_OUT_CHECK_HALT);
}

FN(native_usb_configure_endpoints) void native_usb_configure_endpoints(u32 alternate)
{
    const u8 *alt = usb_alternate_record(alternate);
    const u8 *ep = usb_endpoint_list(alt);

    usb_read_packet_size(ep, BULK_IN);
    usb_read_packet_size(ep, BULK_OUT);
    usb_install_endpoint(ep, BULK_IN);
    usb_install_endpoint(usb_endpoint_list(alt), BULK_OUT);
    usb_restart_endpoint(&USB_IO(endpoint_control[BULK_IN]), 0);
    usb_restart_endpoint(&USB_IO(endpoint_control[BULK_OUT]), 1);
    usb_set_endpoint_mask(BULK_IN, 1);
    usb_set_endpoint_mask(BULK_OUT, 1);

    USB_DEVICE.ep_in = USB_PIPE_IDLE;
    USB_DEVICE.ep_out = USB_PIPE_IDLE;
    USB_DEVICE.cbi = USB_PIPE_IDLE;
    if (USB_ALT_BYTE(alt, protocol) == USB_PROTO_BOT) {
        USB_DEVICE.interface_no = USB_BOT_INTERFACE;
        USB_DEVICE.ep_length[INTERRUPT_IN] = 0;
        USB_DEVICE.endpoint_address[INTERRUPT_IN] = 0;
        usb_set_endpoint_mask(INTERRUPT_IN, 0);
    } else {
        USB_DEVICE.interface_no = USB_CBI_INTERFACE;
        ep = usb_endpoint_list(alt);
        usb_read_packet_size(ep, INTERRUPT_IN);
        usb_install_endpoint(ep, INTERRUPT_IN);
        usb_restart_endpoint(&USB_IO(endpoint_control[INTERRUPT_IN]), 1);
        usb_set_endpoint_mask(INTERRUPT_IN, 1);
    }

    if (USB_DEVICE.configuration == USB_CONFIGURED_STATE) {
        USB_IO(endpoint[BULK_IN].address) |= USB_EP_ENABLE;
        USB_IO(endpoint[BULK_OUT].address) |= USB_EP_ENABLE;
        if (!USB_DEVICE.interface_no)
            USB_IO(endpoint[INTERRUPT_IN].address) &= USB_CLEAR_BITS8(USB_EP_ENABLE);
        else
            USB_IO(endpoint[INTERRUPT_IN].address) |= USB_EP_ENABLE;
    }
    USB_IO(sequence) |= USB_SEQUENCE_CONFIGURE;
}
