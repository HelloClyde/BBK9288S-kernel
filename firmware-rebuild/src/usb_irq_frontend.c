#include "native_usb_interrupt_sample.h"
#include "native_usb_wait.h"
#include "native_usb_device_flags.h"
#include "native_usb_endpoint_event.h"
#include "native_interrupt_entry.h"
#include "native_usb_dma_registers.h"
#include "usb_task_abi.h"
#include "physical_read_cpu.h"
/* Explicit zero definitions keep the BSS declarations in a stable order.
 * These are NOLOAD objects. They contribute no initializer bytes to the
 * image. Only startup and task code establish live values. */
volatile UsbDeviceMemory native_usb_device_ram __attribute__((used,aligned(4),section(".bss.native_usb_device_ram"))) = {0};
_Static_assert(sizeof(native_usb_device_ram)==65996,"native_usb_device_ram extent");
volatile UsbSession native_usb_storage_state __attribute__((used,aligned(4),section(".bss.native_usb_storage_state"))) = {0};
_Static_assert(sizeof(native_usb_storage_state)==72,"native_usb_storage_state extent");
volatile u32 native_usb_storage_busy __attribute__((used,aligned(4),section(".bss.native_usb_storage_busy"))) = {0};
_Static_assert(sizeof(native_usb_storage_busy)==4,"native_usb_storage_busy extent");
volatile u32 native_usb_storage_device __attribute__((used,aligned(4),section(".bss.native_usb_storage_device"))) = {0};
_Static_assert(sizeof(native_usb_storage_device)==4,"native_usb_storage_device extent");
volatile u32 native_usb_media_sector_size __attribute__((used,aligned(4),section(".bss.native_usb_media_sector_size"))) = {0};
_Static_assert(sizeof(native_usb_media_sector_size)==4,"native_usb_media_sector_size extent");
volatile UsbBot native_usb_bot __attribute__((used,aligned(4),section(".bss.native_usb_bot"))) = {0};
_Static_assert(sizeof(native_usb_bot)==2100,"native_usb_bot extent");
volatile u32 native_usb_register_errors __attribute__((used,aligned(4),section(".bss.native_usb_register_errors"))) = {0};
_Static_assert(sizeof(native_usb_register_errors)==4,"native_usb_register_errors extent");
volatile u32 native_usb_fifo_errors __attribute__((used,aligned(4),section(".bss.native_usb_fifo_errors"))) = {0};
_Static_assert(sizeof(native_usb_fifo_errors)==4,"native_usb_fifo_errors extent");
volatile UsbLatchedInterrupts native_usb_irq_sample_bytes __attribute__((used,aligned(4),section(".bss.native_usb_irq_sample_bytes"))) = {0};
_Static_assert(sizeof(native_usb_irq_sample_bytes)==33,"native_usb_irq_sample_bytes extent");

/* IRQ entry keeps the 72-byte save and RETI in the CPU blocks.
 * CALL is compiler generated. The task entry has a separate noreturn
 * provider and retains its complete hardware frame including the tail. */
#define USB_IRQ(n,body) \
    C33_IRQ_CHECK(body); \
    FN(n) __attribute__((noinline)) void n(void) { \
        __asm__ volatile("pushn %%r15\nld.w %%r0, %%alr\nld.w %%r1, %%ahr\npushn %%r1" ::: "memory"); \
        body(); \
        __asm__ volatile("popn %%r1\nld.w %%ahr, %%r1\nld.w %%alr, %%r0\npopn %%r15\nreti" ::: "memory"); \
        __builtin_unreachable(); \
    }
USB_IRQ(native_usb_dma_irq,native_usb_commit_write)
USB_IRQ(native_usb_timer0_irq,native_usb_tick_irq_body)
USB_IRQ(native_usb_timer1_irq,native_usb_tick_irq_body)
USB_IRQ(native_usb_irq,native_usb_collect_irq)
#include "native_cpu_ie.h"
/* Entry without a caller frame. Enable IE while preserving all other
 * saved PSR bits and restore R0 before saving the 72-byte task frame. */
FN(native_usb_task_entry) __attribute__((noinline)) void native_usb_task_entry(void)
{
    register unsigned psr __asm__("r0");
    __asm__ volatile("ld.w %0, %%psr" : "=r"(psr) :: "memory");
    psr|=C33_PSR_IE;
    __asm__ volatile("ld.w %%psr, %0\npopn %%r0" :: "r"(psr) : "memory","cc");
    __asm__ volatile("pushn %%r15\nld.w %%r0, %%alr\nld.w %%r1, %%ahr\npushn %%r1" ::: "memory");
    /* Keep the original restore tail in the object despite the noreturn
     * task. The empty asm goto emits no instructions. There is no hardware
     * branch to the label and the compiler must emit one direct CALL. */
    __asm__ goto ("" : : : : restore_tail);
    native_usb_task();
restore_tail:
    __asm__ volatile("popn %%r1\nld.w %%ahr, %%r1\nld.w %%alr, %%r0\npopn %%r15\nreti" ::: "memory");
    __builtin_unreachable();
}
enum {
    USB_TIMER_IRQ_BIT = 1,
    USB_DEVICE_MASK_ONCE_BIT = 6
};
_Static_assert((1u << USB_DEVICE_MASK_ONCE_BIT) == USB_IRQ_DEVICE_MASK_ONCE,
               "device IRQ single-shot mask");

FN(native_usb_tick_irq_body) __attribute__((noinline)) void native_usb_tick_irq_body(void)
{
    USB_DEVICE.ticks = (u8)(USB_DEVICE.ticks + 1u);
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[5]), USB_TIMER_IRQ_BIT);
}

FN(native_usb_collect_irq) __attribute__((noinline)) void native_usb_collect_irq(void)
{
    /* Keep the port sample in a local until the point where the stock
     * handler explicitly samples the latch again. A device or EP0 event
     * accumulates before ACK. All other groups ACK before accumulation. */
    const u8 summary = USB_IO(irq.summary);
    native_usb_irq_sample_bytes.summary = summary;
    USB_DEVICE.irq.summary |= summary;
    if (summary & USB_IRQ_DEVICE) {
        const u8 device = USB_IO(irq.device);
        native_usb_irq_sample_bytes.device = device;
        if (device & USB_IRQ_DEVICE_MASK_ONCE)
            physical_atomic_clear(C33_REG_ADDR(USB_IO(mask.device)), USB_DEVICE_MASK_ONCE_BIT);
        const u8 pending = USB_DEVICE.irq.device;
        const u8 acknowledged = native_usb_irq_sample_bytes.device;
        USB_DEVICE.irq.device = pending | acknowledged;
        USB_IO(irq.device) = acknowledged;
    }
    if (native_usb_irq_sample_bytes.summary & USB_IRQ_ENDPOINT) {
        const u8 endpoint = USB_IO(irq.endpoint);
        native_usb_irq_sample_bytes.endpoint = endpoint;
        USB_IO(irq.endpoint) = endpoint;
        USB_DEVICE.irq.endpoint |= endpoint;
        if (endpoint & USB_IRQ_BULK_IN) {
            const u8 in = USB_IO(irq.data[0]);
            native_usb_irq_sample_bytes.data_in = in;
            USB_IO(irq.data[0]) = in;
            USB_DEVICE.irq.data_in |= in;
        }
        if (native_usb_irq_sample_bytes.endpoint & USB_IRQ_BULK_OUT) {
            const u8 out = USB_IO(irq.data[1]);
            native_usb_irq_sample_bytes.data_out = out;
            USB_IO(irq.data[1]) = out;
            USB_DEVICE.irq.data_out |= out;
        }
        if (native_usb_irq_sample_bytes.endpoint & USB_IRQ_INTERRUPT_IN) {
            const u8 interrupt_in = USB_IO(irq.data[2]);
            native_usb_irq_sample_bytes.interrupt_in = interrupt_in;
            USB_IO(irq.data[2]) = interrupt_in;
            USB_DEVICE.irq.interrupt_in |= interrupt_in;
        }
    }
    if (native_usb_irq_sample_bytes.summary & USB_IRQ_TRANSFER) {
        const u8 transfer = USB_IO(irq.transfer);
        native_usb_irq_sample_bytes.transfer = transfer;
        USB_IO(irq.transfer) = transfer;
        USB_DEVICE.irq.transfer |= transfer;
    }
    if (native_usb_irq_sample_bytes.summary & USB_IRQ_BUS) {
        const u8 bus = USB_IO(irq.bus);
        native_usb_irq_sample_bytes.bus = bus;
        USB_IO(irq.bus) = bus;
        USB_DEVICE.irq.bus |= bus;
    }
    if (native_usb_irq_sample_bytes.summary & USB_IRQ_EP0) {
        const u8 ep0 = USB_IO(irq.ep0);
        native_usb_irq_sample_bytes.ep0 = ep0;
        USB_DEVICE.irq.ep0 |= ep0;
        USB_IO(irq.ep0) = ep0;
    }
    USB_IO(irq.summary) = native_usb_irq_sample_bytes.summary & USB_CLEAR_BITS8(USB_IRQ_SETUP_PENDING);
    C33_IRQ_AUXILIARY[9] = 64;
    native_ros_iset_flg(BBK_USB_TASK_FLAGS, BBK_USB_IRQ_PENDING);
}
/* Independent volatile reads and stores keep the original IRQ priority.
 * A latched bulk completion takes precedence over the pipe bits. */
FN(native_usb_decode_endpoint_flags) void native_usb_decode_endpoint_flags(void)
{
    if (USB_DEVICE.irq.endpoint & USB_IRQ_BULK_IN) {
        if(USB_DEVICE.event_code.bulk_in==USB_EVENT_BULK_IN_COMPLETE)USB_DEVICE.irq.data_in=0;
        else{
            USB_DEVICE.irq.data_in&=USB_IO(mask.data[0]);
            if (USB_DEVICE.irq.data_in & USB_IRQ_IN_CHECK_HALT)
                USB_DEVICE.event_code.bulk_in = USB_EVENT_IN_CHECK_HALT;
            if (USB_DEVICE.irq.data_in & USB_IRQ_OUT_CHECK_HALT)
                USB_DEVICE.event_code.bulk_in = USB_EVENT_OUT_CHECK_HALT;
            if (USB_DEVICE.irq.data_in & USB_IRQ_IN_COMPLETE)
                USB_DEVICE.event_code.bulk_in = USB_EVENT_IN_COMPLETE;
            if (USB_DEVICE.irq.data_in & USB_IRQ_OUT_READY)
                USB_DEVICE.event_code.bulk_in = USB_EVENT_OUT_READY;
            USB_DEVICE.irq.data_in=0;
        }
    }
    if (USB_DEVICE.irq.endpoint & USB_IRQ_BULK_OUT) {
        if(USB_DEVICE.event_code.bulk_out==USB_EVENT_BULK_OUT_COMPLETE)USB_DEVICE.irq.data_out=0;
        else{
            USB_DEVICE.irq.data_out&=USB_IO(mask.data[1]);
            if (USB_DEVICE.irq.data_out & USB_IRQ_IN_CHECK_HALT)
                USB_DEVICE.event_code.bulk_out = USB_EVENT_IN_CHECK_HALT;
            if (USB_DEVICE.irq.data_out & USB_IRQ_OUT_CHECK_HALT)
                USB_DEVICE.event_code.bulk_out = USB_EVENT_OUT_CHECK_HALT;
            if (USB_DEVICE.irq.data_out & USB_IRQ_IN_COMPLETE)
                USB_DEVICE.event_code.bulk_out = USB_EVENT_IN_COMPLETE;
            if (USB_DEVICE.irq.data_out & USB_IRQ_OUT_READY)
                USB_DEVICE.event_code.bulk_out = USB_EVENT_OUT_READY;
            USB_DEVICE.irq.data_out=0;
        }
    }
    if (USB_DEVICE.irq.endpoint & USB_IRQ_INTERRUPT_IN) {
        USB_DEVICE.irq.interrupt_in&=USB_IO(mask.data[2]);
        if (USB_DEVICE.irq.interrupt_in & USB_IRQ_IN_CHECK_HALT)
            USB_DEVICE.event_code.interrupt_in = USB_EVENT_IN_CHECK_HALT;
        if (USB_DEVICE.irq.interrupt_in & USB_IRQ_OUT_CHECK_HALT)
            USB_DEVICE.event_code.interrupt_in = USB_EVENT_OUT_CHECK_HALT;
        if (USB_DEVICE.irq.interrupt_in & USB_IRQ_IN_COMPLETE)
            USB_DEVICE.event_code.interrupt_in = USB_EVENT_IN_COMPLETE;
        if (USB_DEVICE.irq.interrupt_in & USB_IRQ_OUT_READY)
            USB_DEVICE.event_code.interrupt_in = USB_EVENT_OUT_READY;
        USB_DEVICE.irq.interrupt_in=0;
    }
    USB_DEVICE.irq.endpoint=0;
}
FN(native_usb_decode_irq_flags) void native_usb_decode_irq_flags(void)
{
    native_usb_ie_clear();
    if (USB_DEVICE.irq.summary & USB_IRQ_DEVICE) {
        if (USB_DEVICE.irq.device & USB_IRQ_CHECK_VBUS) {
            u32 vbus = (u8)native_usb_vbus();
            if (!vbus) {
                USB_DEVICE.events |= USB_DEVICE_VBUS_LOST;
                USB_DEVICE.irq.summary = vbus;
            }
        } else if (USB_DEVICE.irq.device & USB_IRQ_RESET) {
            USB_DEVICE.events |= USB_DEVICE_BUS_RESET;
            USB_DEVICE.irq.summary = 0;
        } else if (USB_DEVICE.irq.device & USB_IRQ_SUSPEND) {
            USB_DEVICE.events |= USB_DEVICE_SUSPEND;
            USB_DEVICE.irq.summary = 0;
        }
        if (USB_DEVICE.irq.device & USB_IRQ_ADDRESS_CHANGED) {
            u32 address = USB_IO(device_address) & 127;
            USB_DEVICE.configuration = address != 0;
        }
        USB_DEVICE.irq.device = 0;
    }
    if (USB_DEVICE.irq.summary & USB_IRQ_BUS) {
        if (USB_DEVICE.irq.bus & USB_IRQ_BUS_CONTROL_COUNT)
            USB_DEVICE.event_code.control = USB_EVENT_CONTROL_COUNT;
        if (USB_DEVICE.irq.bus & USB_IRQ_BUS_IN_DONE)
            USB_DEVICE.event_code.bulk_in = USB_EVENT_BULK_IN_COMPLETE;
        if (USB_DEVICE.irq.bus & USB_IRQ_BUS_OUT_DONE)
            USB_DEVICE.event_code.bulk_out = USB_EVENT_BULK_OUT_COMPLETE;
    }
    if (USB_DEVICE.irq.summary & USB_IRQ_EP0) {
        USB_DEVICE.irq.ep0&=USB_IO(mask.ep0);
        if (USB_DEVICE.irq.ep0 & USB_IRQ_IN_CHECK_HALT)
            USB_DEVICE.event_code.control = USB_EVENT_IN_CHECK_HALT;
        if (USB_DEVICE.irq.ep0 & USB_IRQ_OUT_CHECK_HALT)
            USB_DEVICE.event_code.control = USB_EVENT_OUT_CHECK_HALT;
        if (USB_DEVICE.irq.ep0 & USB_IRQ_IN_COMPLETE)
            USB_DEVICE.event_code.control = USB_EVENT_IN_COMPLETE;
        if (USB_DEVICE.irq.ep0 & USB_IRQ_OUT_READY)
            USB_DEVICE.event_code.control = USB_EVENT_OUT_READY;
        USB_DEVICE.irq.ep0=0;
    }
    if (USB_DEVICE.irq.summary & USB_IRQ_ENDPOINT)
        native_usb_decode_endpoint_flags();
    if (USB_IO(irq.summary) & USB_IRQ_SETUP_PENDING)
        USB_DEVICE.flags |= USB_EP0_SETUP_PENDING;
    USB_DEVICE.irq.summary = 0;
    native_usb_ie_set();
}
