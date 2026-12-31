/* SPDX-License-Identifier: Apache-2.0
 * USB startup and detach on the original board. IO and shared flags are
 * volatile. Preserve the order of individual byte accesses at each port.
 */
#include "native_usb_endpoint_bits.h"
#include "native_usb_line.h"
#include "native_usb_device_flags.h"
#include "native_usb_states.h"
#include "native_usb_command_result.h"
#include "native_usb_dma_registers.h"
#include "usb_control_abi.h"
#include "native_usb_rail.h"
#include "native_runtime_bytes.h"
FN(native_usb_soc_hook) void native_usb_soc_hook(void) {}
FN(native_usb_init_hook) void native_usb_init_hook(void) {}

FN(native_usb_soc_init) void native_usb_soc_init(void)
{
    BBK_RAIL_CONTROL[21] &= 0x7f;
    usb_write_rail(USB_RAIL_ATTACH);
    C33_IRQ_AUXILIARY[3] = 6;
    C33_IRQ_AUXILIARY[9] = 255;
    C33_IRQ_AUXILIARY[6] |= 64;
    native_usb_soc_hook();
    USB_PORT_BYTE(USB_DEVICE.controller_base, select[0]) &= 0xef;
    USB_PORT_BYTE(USB_DEVICE.controller_base, pins[15]) &= 0x7f;
    USB_IRQ_BYTE(USB_DEVICE.controller_base, priority[4]) |= 0x70;
    USB_IRQ_BYTE(USB_DEVICE.controller_base, enable[1]) &= 0xf7;
    USB_IRQ_BYTE(USB_DEVICE.controller_base, flags[1]) |= 8;
}

FN(native_usb_vbus) u32 native_usb_vbus(void)
{
    return USB_IO(line_status) >> USB_VBUS_SHIFT;
}

FN(native_usb_device_state_init) void native_usb_device_state_init(void)
{
    USB_DEVICE.configuration = USB_DEFAULT_STATE;
    USB_DEVICE.interface_no = USB_BOT_INTERFACE;
    USB_DEVICE.state180 = 0;
    USB_DEVICE.flags = 0;
    USB_DEVICE.events = 0;
    USB_DEVICE.retries.control = 0;
    USB_DEVICE.retries.bulk_in = 0;
    USB_DEVICE.retries.bulk_out = 0;
    USB_DEVICE.retries.interrupt_in = 0;
    USB_DEVICE.alternate = 0;

    USB_DEVICE.control_pointer = 0;
    USB_DEVICE.control_count = 0;
    USB_DEVICE.control_remaining = 0;
    USB_DEVICE.control_offset = 0;
    USB_DEVICE.ep_length[2] = 0;
    USB_DEVICE.ep_length[1] = 0;
    USB_DEVICE.ep_length[0] = 0;
    USB_DEVICE.max_packet = 0;
    USB_DEVICE.event_code.bulk_in = 0;
    USB_DEVICE.event_code.control = 0;
    USB_DEVICE.event_code.interrupt_in = 0;
    USB_DEVICE.event_code.bulk_out = 0;
    for (u32 i = 0; i < sizeof(USB_DEVICE.control_reply); i++)
        USB_DEVICE.control_reply[i] = 0;
}

enum {
    USB_COMMAND_BYTES = offsetof(UsbSession,reserved) - offsetof(UsbSession,command),
    USB_REPLY_AND_WRITE_BYTES = offsetof(UsbSession,connect) - offsetof(UsbSession,reply)
};
_Static_assert(USB_COMMAND_BYTES==2 && USB_REPLY_AND_WRITE_BYTES==12,
               "session initialization excludes padding and ROS notices");
FN(native_usb_storage_state_init) void native_usb_storage_state_init(void)
{
    native_runtime_memset((native_addr32)&USB_SESSION.command,0,USB_COMMAND_BYTES);
    native_runtime_memset((native_addr32)&USB_SESSION.reply,0,USB_REPLY_AND_WRITE_BYTES);
    USB_DEVICE.active=0;
}
FN(native_usb_software_reset) void native_usb_software_reset(void)
{
    /* Each pending byte is four bytes from its neighbour. The bytes
     * between latches are not part of this reset. */
    const u32 first = offsetof(UsbDeviceFields, irq.summary);
    const u32 last = offsetof(UsbDeviceFields, irq.interrupt_in);
    for (u32 i = first; i <= last; i += 4)
        USB_DEVICE.irq_latches[i - offsetof(UsbDeviceFields, irq)] = 0;

    USB_DEVICE.reg3e = 0;
    USB_DEVICE.ticks = 0;
    USB_DEVICE.status = USB_RESULT_PASSED;
    USB_DEVICE.command_flags = 0;
    USB_DEVICE.transfer44 = 0;
    USB_DEVICE.transfer40 = 0;
    USB_DEVICE.transfer48 = 0;
    USB_DEVICE.ep0 = USB_EP0_IDLE;
    USB_DEVICE.ep_in = USB_PIPE_IDLE;
    USB_DEVICE.ep_out = USB_PIPE_IDLE;
    USB_DEVICE.cbi = USB_PIPE_IDLE;
    USB_DEVICE.bulk_phase = USB_BULK_WAIT_CBW;
    USB_DEVICE.bot_state = USB_COMMAND_IDLE;
    native_usb_register_errors = 0;
    native_usb_fifo_errors = 0;
    native_usb_device_state_init();
    native_usb_bot_init();
}

/* The self-test uses the writable field width for each probe.
 * Always read back before the next store. A failed probe leaves the
 * register and error accounting exactly at the failing pattern. */
static inline __attribute__((always_inline))
int usb_probe_register(volatile u8 *reg, u8 mask)
{
    *reg = mask;
    if (*reg != mask) return 0;
    *reg = (u8)(0x55 & mask);
    if (*reg != (0x55 & mask)) return 0;
    *reg = (u8)(0xaa & mask);
    if (*reg != (0xaa & mask)) return 0;
    *reg = 0;
    return *reg == 0;
}

/* The controller returns the high byte before the low byte.
 * Keep the two checks and the final empty check distinct. */
static inline __attribute__((always_inline))
u32 usb_probe_fifo_count(void)
{
    u32 high = USB_IO(fifo_count_high);
    u32 low = USB_IO(fifo_count_low);
    return (high << 8) | low;
}
enum {
    USB_PROBE_DMA_RESET = 0x02,
    USB_PROBE_DMA_BUSY = 0x80,
    USB_FIFO_PROBE_BYTES = 4
};

/* A failed data comparison leaves READ set, as on the factory path.
 * End the write before sampling the count twice. Polling once or moving
 * the empty check before clearing READ changes the device transaction. */
static inline __attribute__((always_inline))
int usb_probe_fifo(void)
{
    USB_IO(control3f) = 8;
    USB_IO(sequence) |= USB_SEQUENCE_CONFIGURE;
    USB_IO(fifo_address_high) = 0;
    USB_IO(fifo_address_low) = 0;
    USB_IO(fifo_control) |= USB_FIFO_WRITE;
    USB_IO(fifo_data) = 0;
    USB_IO(fifo_data) = 0xff;
    USB_IO(fifo_data) = 0x55;
    USB_IO(fifo_data) = 0xaa;
    USB_IO(fifo_control) &= USB_CLEAR_BITS8(USB_FIFO_WRITE);
    if (usb_probe_fifo_count() != USB_FIFO_PROBE_BYTES) return 0;
    if (usb_probe_fifo_count() != USB_FIFO_PROBE_BYTES) return 0;

    USB_IO(fifo_control) |= USB_FIFO_READ;
    if (USB_IO(fifo_data) != 0) return 0;
    if (USB_IO(fifo_data) != 0xff) return 0;
    if (USB_IO(fifo_data) != 0x55) return 0;
    if (USB_IO(fifo_data) != 0xaa) return 0;
    USB_IO(fifo_control) &= USB_CLEAR_BITS8(USB_FIFO_READ);
    return usb_probe_fifo_count() == 0;
}

FN(native_usb_register_test) u32 native_usb_register_test(u32 repeat)
{
    u32 reg_error, fifo_error;
    do {
        USB_IO(sequence) |= USB_SEQUENCE_CONFIGURE;
        USB_IO(dma_control) |= USB_PROBE_DMA_RESET;
        while (USB_IO(dma_control) & USB_PROBE_DMA_BUSY) {}

        /* Failure before FIFO setup increments both counters. */
        reg_error = 1;
        fifo_error = 1;
        if (!usb_probe_register(&USB_IO(mask.data[0]), 0x7f)) goto done;
        if (!usb_probe_register(&USB_IO(device_address), USB_ADDRESS_MASK)) goto done;
        if (!usb_probe_register(&USB_IO(dma_count[0]), 0xff)) goto done;
        if (!usb_probe_register(&USB_IO(dma_cfg97), 0x0f)) goto done;
        if (!usb_probe_register(&USB_IO(endpoint[0].size_low), 0xff)) goto done;
        reg_error = 0;
        fifo_error = !usb_probe_fifo();
done:
        if (reg_error) ++native_usb_register_errors;
        if (fifo_error) ++native_usb_fifo_errors;
    } while (repeat);
    return reg_error || fifo_error;
}

static inline __attribute__((always_inline))
u32 usb_descriptor_position(void)
{
    u32 high = USB_IO(descriptor_high);
    u32 low = USB_IO(descriptor_low);
    return (high << 8) | low;
}

static inline __attribute__((always_inline))
void usb_copy_descriptor(const u8 *record, u32 bytes)
{
    for (u16 i = 0; i < bytes; i++) USB_IO(descriptor_data) = record[i];
}

FN(native_usb_descriptor_init) void native_usb_descriptor_init(void)
{
    USB_IO(descriptor_high) = 0;
    USB_IO(descriptor_low) = USB_DESCRIPTOR_RAM_START;
    USB_DEVICE.device_index = usb_descriptor_position();
    usb_copy_descriptor(native_usb_device_descriptor, USB_DEVICE_DESCRIPTOR_BYTE(length));
    USB_DEVICE.config_index = usb_descriptor_position();
    usb_copy_descriptor(native_usb_config_descriptor, USB_CONFIG_BYTE(length));

    for (u16 alt = 0; alt < USB_ALT_COUNT; alt++) {
        const u8 *record = usb_alternate_record(alt);
        /* The interface length comes from the first ROM entry. */
        usb_copy_descriptor(record, USB_ALT_BYTE(native_usb_alternate_descriptors, length));
        for (u16 i = 0; i < USB_ALT_BYTE(record, endpoint_count); i++) {
            u32 address = (u32)usb_endpoint_list(record) + i * sizeof(UsbRomEndpoint);
            const u8 *ep = (const u8 *)address;
            usb_copy_descriptor(ep, USB_EP_BYTE(ep, 0, length));
        }
    }
    for (u16 i = 0; i < USB_STRING_COUNT; i++) {
        USB_STRING_INDEX(i) = usb_descriptor_position();
        const u8 *text = (const u8 *)native_boot_ram_storage.descriptor[i];
        usb_copy_descriptor(text, USB_STRING_BYTE(text, length));
    }
}

FN(native_usb_hardware_init) void native_usb_hardware_init(void)
{
    if (native_usb_register_test(0) == 1) native_usb_halt3(2);
    USB_IO(irq.ep0) = USB_IRQ_ACK_ALL;
    USB_IO(irq.data[0]) = USB_IRQ_ACK_ALL;
    USB_IO(irq.data[1]) = USB_IRQ_ACK_ALL;
    USB_IO(irq.data[2]) = USB_IRQ_ACK_ALL;
    USB_IO(irq.endpoint) = USB_IRQ_ACK_ALL;
    USB_IO(irq.transfer) = USB_IRQ_ACK_ALL;
    USB_IO(irq.bus) = USB_IRQ_ACK_ALL;
    USB_IO(irq.device) = USB_IRQ_ACK_ALL;
    USB_IO(irq.summary) = USB_IRQ_ACK_ALL;

    USB_IO(mask.summary) |= USB_IRQ_DEVICE;
    USB_IO(mask.summary) |= USB_IRQ_ENDPOINT;
    USB_IO(mask.summary) |= USB_IRQ_TRANSFER;
    USB_IO(mask.summary) |= USB_IRQ_BUS;
    USB_IO(mask.summary) |= USB_IRQ_EP0;

    USB_IO(mask.device) |= USB_IRQ_CHECK_VBUS;
    USB_IO(mask.device) |= USB_IRQ_ADDRESS_CHANGED;
    USB_IO(mask.endpoint) |= USB_IRQ_BULK_IN;
    USB_IO(mask.endpoint) |= USB_IRQ_BULK_OUT;
    USB_IO(mask.endpoint) |= USB_IRQ_INTERRUPT_IN;

    USB_IO(mask.bus) |= USB_IRQ_BUS_IN_DONE;
    USB_IO(mask.bus) |= USB_IRQ_BUS_OUT_DONE;
    USB_IO(mask.bus) |= USB_IRQ_BUS_CONTROL_COUNT;
    USB_IO(control21) = 0;
    USB_IO(control23) = USB_CONTROL23_DETACH;
    USB_IO(control24) = 0;
    USB_IO(dma_cfg94) &= 0xf7;
    USB_IO(dma_cfg94) |= 4;
    USB_IO(dma_cfg94) |= 2;
    USB_IO(dma_cfg94) |= 128;
    USB_IO(dma_cfg95) |= 8;
    USB_IO(dma_cfg95) |= 1;
    native_usb_descriptor_init();

    /* The eight buffer slots use separate high and low byte writes. */
    enum {
        FIRST = offsetof(struct UsbPortBytes, buffer_config),
        LIMIT = FIRST + sizeof(((struct UsbPortBytes *)0)->buffer_config)
    };
    _Static_assert(LIMIT - FIRST == 8 * 2, "controller buffer register pairs");
    USB_IO(buffer_config[0]) = 2;
    USB_IO(buffer_config[1]) = 0;
    USB_IO(buffer_config[2]) = 2;
    USB_IO(buffer_config[3]) = 128;
    for (u32 p = FIRST + 4; p <= LIMIT - 2; p += 2) {
        USB_IO(buffer_config[p - FIRST]) = 3;
        USB_IO(buffer_config[p + 1 - FIRST]) = 0;
    }
}

static inline __attribute__((always_inline))
void usb_disconnect_lines(void)
{
    USB_IO(control23) = (USB_IO(control23) & USB_CLEAR_BITS8(USB_CONTROL23_MODE)) |
                         USB_CONTROL23_DETACH;
    USB_IO(control23) &= USB_CLEAR_BITS8(USB_CONTROL23_LINK_ENABLE);
    USB_IO(control21) &= USB_CLEAR_BITS8(USB_CONTROL21_CONNECT);
    USB_IO(control21) &= USB_CLEAR_BITS8(USB_CONTROL21_ATTACH);
}

static inline __attribute__((always_inline))
void usb_request_connection(void)
{
    USB_DEVICE.events = (USB_DEVICE.events & USB_CLEAR_BITS8(USB_DEVICE_VBUS_LOST)) |
                         USB_DEVICE_NEEDS_CONNECT;
}

FN(native_usb_controller_init) void native_usb_controller_init(void)
{
    native_usb_trace_noop(0);
    native_usb_storage_state_init();
    native_usb_software_reset();
    native_usb_hardware_init();
    native_usb_trace_noop(1);

    /* Only startup publishes the request before disconnecting the lines.
     * Preserve the second event update after the voltage transition. */
    USB_DEVICE.events |= USB_DEVICE_NEEDS_CONNECT;
    usb_disconnect_lines();
    usb_write_rail(USB_RAIL_TRANSIENT);
    for (volatile u32 i = 0; i <= USB_RAIL_DELAY_STEPS - 1; i++) {}
    usb_write_rail(USB_RAIL_SETTLED);
    usb_request_connection();
}

FN(native_usb_init) void native_usb_init(void)
{
    USB_DEVICE.controller_base = USB_BOARD_BASE;
    native_usb_soc_init();
    native_usb_controller_init();
    USB_DEVICE.attached = 0;
    native_usb_init_hook();
}

FN(native_usb_detach) void native_usb_detach(void)
{
    native_usb_trace_noop(1);
    usb_disconnect_lines();
    usb_request_connection();
}
