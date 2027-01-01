#include "native_usb_endpoint_bits.h"
#include "native_usb_line.h"
#include "native_usb_wait.h"
#include "native_usb_device_flags.h"
#include "native_usb_states.h"
#include "native_usb_status_io.h"
#include "usb_task_abi.h"
#include "native_usb_rail.h"
#include "native_runtime_bytes.h"
/* The mailbox receives the link immediately before its 10-byte payload.
 * Use the persistent session record; the ROS receiver outlives this call. */
static inline __attribute__((always_inline))
void publish_connection_notice(volatile UsbNotice *notice, u8 event)
{
    notice->source.family = BBK_USB_NOTICE_FAMILY;
    notice->source.event = event;
    native_runtime_memcpy((native_addr32)&notice->delivered, (native_addr32)&notice->source, sizeof(UsbMessageFields));
    notice->link.next = 0;
    native_usb_system_notify(BBK_SYSTEM_MAILBOX, &notice->link);
}

/* Always apply the original AND mask, even if the ROS wait returned an error.
 * Only the low interrupt bit is consumed among the accepted wake bits. */
static inline __attribute__((always_inline))
void wait_for_usb_signal(volatile u32 *pattern)
{
    native_ros_twai_flg(pattern, BBK_USB_TASK_FLAGS, BBK_USB_WAIT_MASK,
                        BBK_USB_WAIT_ANY, BBK_SYSTEM_WAIT_FOREVER);
    native_ros_clr_flg(BBK_USB_TASK_FLAGS, BBK_USB_RETAIN_FLAGS);
}

FN(native_usb_line_state) u32 native_usb_line_state(void){return USB_IO(line_status)&USB_LINE_BITS;}
FN(native_usb_attach_line) void native_usb_attach_line(void)
{
    if(USB_SESSION.pending)return;
    usb_write_rail(USB_RAIL_ATTACH);USB_IO(control21) |= USB_CONTROL21_ATTACH;
    USB_IO(control21) |= USB_CONTROL21_LINK_ENABLE;
    USB_IO(control23) |= USB_CONTROL23_LINK_ENABLE;
    USB_IO(control23) = (USB_IO(control23) & USB_CLEAR_BITS8(USB_CONTROL23_MODE)) | USB_CONTROL23_ATTACH;
    u32 attempts = 0;
    while (attempts < USB_ATTACH_POLLS) {
        if ((u8)native_usb_line_state() == USB_LINE_READY) break;
        ++attempts;
    }
    if (attempts >= USB_ATTACH_POLLS) native_boot_ram_storage.attach_timeout = 1;
    if(!native_boot_ram_storage.attach_timeout){USB_SESSION.command=BBK_USB_ATTACH_COMMAND;USB_DEVICE.attached=1;USB_SESSION.pending=1;}
}
FN(native_usb_disconnect_line) void native_usb_disconnect_line(void)
{
    if(USB_SESSION.pending)return;
    USB_SESSION.command=BBK_USB_DETACH_COMMAND;USB_DEVICE.active=0;USB_DEVICE.attached=0;
    usb_write_rail(USB_RAIL_TRANSIENT);
    for (volatile u32 i=0; i<=USB_RAIL_DELAY_STEPS-1; i++) {}
    usb_write_rail(USB_RAIL_SETTLED);USB_SESSION.pending=1;
}
FN(native_usb_connect) void native_usb_connect(void)
{
    USB_IO(control21) |= USB_CONTROL21_ATTACH;
    USB_IO(control21) |= USB_CONTROL21_LINK_ENABLE;
    USB_IO(control23) |= USB_CONTROL23_LINK_ENABLE;
    USB_IO(control23) = (USB_IO(control23) & USB_CLEAR_BITS8(USB_CONTROL23_MODE)) | USB_CONTROL23_ATTACH;
    u32 attempts = 0;
    while (attempts < USB_CONNECT_POLLS) {
        if ((u8)native_usb_line_state() == USB_LINE_READY) break;
        ++attempts;
    }
    if (attempts >= USB_CONNECT_POLLS) native_boot_ram_storage.attach_timeout = 1;
    USB_IO(mask.device) |= USB_IRQ_RESET;
    USB_IO(mask.device) |= USB_IRQ_SUSPEND;
    USB_IO(control21) |= USB_CONTROL21_CONNECT;
    USB_DEVICE.events&=USB_CLEAR_BITS8(USB_DEVICE_NEEDS_CONNECT);
}
FN(native_usb_bus_reset) void native_usb_bus_reset(void)
{
    USB_DEVICE.events&=USB_CLEAR_BITS8(USB_DEVICE_BUS_RESET);native_usb_trace_noop(1);USB_IO(control23) &= USB_CLEAR_BITS8(USB_CONTROL23_MODE);
    if(!(USB_DEVICE.flags&USB_EP0_RESET_COMPLETE)){
        USB_IO(ep0_out)|=128;USB_IO(ep0_command) &= USB_CLEAR_BITS8(USB_EP0_DESCRIPTOR_START);USB_IO(mask.ep0) |= USB_IRQ_IN_COMPLETE;
        USB_IO(mask.ep0) |= USB_IRQ_OUT_READY;
        USB_IO(mask.ep0) |= USB_IRQ_IN_CHECK_HALT;
        USB_IO(mask.ep0) |= USB_IRQ_OUT_CHECK_HALT;
        USB_IO(endpoint[0].address) &= USB_CLEAR_BITS8(USB_EP_ENABLE);USB_IO(endpoint[1].address) &= USB_CLEAR_BITS8(USB_EP_ENABLE);USB_IO(endpoint[2].address) &= USB_CLEAR_BITS8(USB_EP_ENABLE);USB_IO(irq.summary) = USB_IRQ_SETUP_PENDING;
        USB_DEVICE.irq.summary=0;USB_DEVICE.irq.device&=0x84;USB_DEVICE.irq.endpoint=0;USB_DEVICE.irq.transfer=0;USB_DEVICE.irq.bus=0;USB_DEVICE.irq.ep0=0;USB_DEVICE.irq.data_in=0;USB_DEVICE.irq.data_out=0;USB_DEVICE.irq.interrupt_in=0;
        USB_DEVICE.ep0=USB_EP0_IDLE;USB_DEVICE.ep_in=USB_PIPE_IDLE;USB_DEVICE.ep_out=USB_PIPE_IDLE;USB_DEVICE.cbi=USB_PIPE_IDLE;USB_DEVICE.bulk_phase=USB_BULK_WAIT_CBW;
        native_usb_device_state_init();native_usb_bot_init();USB_DEVICE.bot_state=USB_COMMAND_IDLE;
        u32 maximum=USB_DEVICE_DESCRIPTOR_BYTE(ep0_max_packet);USB_DEVICE.max_packet=maximum;USB_IO(control3f)=maximum;USB_IO(sequence) |= USB_SEQUENCE_CONFIGURE;USB_DEVICE.flags|=USB_EP0_RESET_COMPLETE;
    }native_usb_trace_noop(2);
}
FN(native_usb_bus_events) void native_usb_bus_events(void)
{
    /* Reset can clear the entire events byte. Read it again before
     * deciding whether suspend is still pending. */
    if (USB_DEVICE.events) {
        if (USB_DEVICE.events & USB_DEVICE_BUS_RESET) native_usb_bus_reset();
        if (USB_DEVICE.events & USB_DEVICE_SUSPEND) native_usb_suspend();
    }
}
FN(native_usb_poll_endpoints) void native_usb_poll_endpoints(void)
{
    if(USB_DEVICE.flags&USB_EP0_SETUP_PENDING){if(USB_DEVICE.ep0==USB_EP0_IDLE)USB_DEVICE.ep0=USB_EP0_SETUP;}
    if(USB_DEVICE.ep_in<=USB_PIPE_WAIT)native_usb_bulk_in();if(USB_DEVICE.ep_out<=USB_PIPE_WAIT)native_usb_bulk_out();if(USB_DEVICE.cbi<=USB_PIPE_WAIT)native_usb_cbi_step();
    if(USB_DEVICE.ep0!=USB_EP0_IDLE)native_usb_ep0_step();
}
FN(native_usb_suspend) void native_usb_suspend(void)
{
    USB_DEVICE.events&=USB_CLEAR_BITS8(USB_DEVICE_SUSPEND);USB_IO(irq.device) = USB_IRQ_DEVICE_MASK_ONCE;USB_IO(mask.device) |= USB_IRQ_DEVICE_MASK_ONCE;
    for(;;){
        u32 flags=USB_DEVICE.flags;
        if(flags&USB_EP0_SIGNAL_RESUME){
            USB_DEVICE.flags=flags&USB_CLEAR_BITS8(USB_EP0_SIGNAL_RESUME);USB_IO(mask.device) &= USB_CLEAR_BITS8(USB_IRQ_DEVICE_MASK_ONCE);native_usb_tick_reset();USB_IO(control21) |= USB_CONTROL21_RESUME;
            while(native_usb_tick_expired(1)!=1){}native_usb_tick_finish();USB_IO(control21) &= USB_CLEAR_BITS8(USB_CONTROL21_RESUME);
            native_usb_ie_clear();USB_DEVICE.irq.device |= USB_IRQ_DEVICE_MASK_ONCE;native_usb_ie_set();
        }
        if(USB_DEVICE.irq.device & USB_IRQ_CHECK_VBUS){
            u32 vbus=native_usb_vbus();native_usb_ie_clear();vbus=(u8)vbus;USB_DEVICE.irq.device &= USB_CLEAR_BITS8(USB_IRQ_CHECK_VBUS);native_usb_ie_set();
            if(!vbus){USB_IO(control21) &= USB_CLEAR_BITS8(USB_CONTROL21_SUSPEND);USB_IO(mask.device) &= USB_CLEAR_BITS8(USB_IRQ_DEVICE_MASK_ONCE);native_usb_detach();return;}break;
        }
        if(USB_DEVICE.irq.device & USB_IRQ_DEVICE_MASK_ONCE){
            u32 line=native_usb_line_state();native_usb_ie_clear();line=(u8)line;USB_DEVICE.irq.device &= USB_CLEAR_BITS8(USB_IRQ_DEVICE_MASK_ONCE);native_usb_ie_set();
            if (line != USB_LINE_READY && line != USB_LINE_BOTH_HIGH){USB_IO(control21) &= USB_CLEAR_BITS8(USB_CONTROL21_SUSPEND);break;}USB_IO(mask.device) |= USB_IRQ_DEVICE_MASK_ONCE;
        }
        if(native_usb_application_active&&USB_DEVICE.active==1&&(signed char)native_boot_ram_storage.read_capacity==1){
            USB_SESSION.reply_ready=0;USB_SESSION.reply=BBK_USB_NO_REPLY;native_usb_detach();USB_DEVICE.attached=0;native_usb_disconnect_line();
            native_boot_ram_storage.read_capacity=0;native_boot_ram_storage.attach_timeout=0;
            publish_connection_notice(&USB_SESSION.disconnect, BBK_USB_DETACHED);
            USB_SESSION.pending = 0;native_fs_refresh_cache();
        }
        volatile u32 pattern;
        wait_for_usb_signal(&pattern);
    }
    native_ros_clr_flg(BBK_USB_TASK_FLAGS, BBK_USB_RETAIN_FLAGS);
}
FN(native_usb_task) __attribute__((noreturn)) void native_usb_task(void)
{
    for(;;){
        if(native_boot_ram_storage.attach_timeout==1){
            usb_write_rail(USB_RAIL_TRANSIENT);
            for (volatile u32 i=0; i<=USB_RAIL_DELAY_STEPS-1; i++) {}
            usb_write_rail(USB_RAIL_SETTLED);
            volatile u32 pattern;
            wait_for_usb_signal(&pattern);
            native_boot_ram_storage.attach_timeout = 0;
        }
        if((u8)native_usb_vbus()==1){
            if(!USB_DEVICE.attached){USB_SESSION.reply_ready=0;USB_SESSION.reply=BBK_USB_NO_REPLY;native_usb_attach_line();}
            if(USB_SESSION.reply_ready==1&&USB_SESSION.reply==BBK_USB_ATTACH_COMMAND){
                u32 accepted=USB_SESSION.accepted;if(accepted==1){
                    USB_SESSION.reply_ready=0;USB_SESSION.reply=BBK_USB_NO_REPLY;BOT.last_lba=USB_DEVICE.media_capacity;BOT.dma_buffer=(u32)&USB_DEVICE.dma_window[0];
                    native_usb_connect();USB_DEVICE.active=accepted;
                }
            }
            if(USB_DEVICE.active==1){native_usb_bus_events();native_usb_poll_endpoints();native_usb_bot_step();native_usb_decode_irq_flags();}
        }else{
            u32 wait=1;
            if(USB_DEVICE.active==1){USB_SESSION.reply_ready=0;USB_SESSION.reply=BBK_USB_NO_REPLY;native_usb_detach();USB_DEVICE.attached=0;native_usb_disconnect_line();wait=0;}
            if(USB_SESSION.reply_ready==1){if(USB_SESSION.reply==BBK_USB_DETACH_COMMAND){USB_SESSION.reply_ready=0;USB_SESSION.reply=BBK_USB_NO_REPLY;}}
            native_boot_ram_storage.attach_timeout=0;
            if (wait) {
                volatile u32 pattern;
                wait_for_usb_signal(&pattern);
            }
        }
        if(USB_SESSION.pending!=1)continue;
        u32 message=USB_SESSION.command;
        if(message==BBK_USB_ATTACH_COMMAND){
            if(!native_boot_ram_storage.attach_timeout){int result=native_usb_system_busy();if(result)continue;
                publish_connection_notice(&USB_SESSION.connect, BBK_USB_ATTACHED);
            }message=USB_SESSION.command;
        }
        if(message==BBK_USB_DETACH_COMMAND){if(native_usb_application_active){
            native_boot_ram_storage.attach_timeout=0;native_boot_ram_storage.read_capacity=0;
            publish_connection_notice(&USB_SESSION.disconnect, BBK_USB_DETACHED);
            USB_SESSION.pending = 0;
        }}
    }
}
