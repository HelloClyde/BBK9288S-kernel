#include "native_usb_endpoint_bits.h"
#include "native_usb_endpoint_event.h"
#include "native_usb_states.h"
#include "native_usb_command_result.h"
#include "usb_cbi_status.h"
FN(native_usb_cbi_status_start) void native_usb_cbi_status_start(void)
{
    if(USB_DEVICE.bot_state!=USB_COMMAND_STATUS){
        USB_IO(sequence) |= USB_SEQUENCE_RECOVER;USB_DEVICE.bot_state=USB_COMMAND_RECOVERY;USB_DEVICE.cbi=USB_PIPE_HALTED;USB_DEVICE.ep_in=USB_PIPE_HALTED;USB_DEVICE.ep_out=USB_PIPE_HALTED;return;
    }
    u32 status=USB_IO(irq.data[0]);USB_IO(irq.data[0])=status;status=USB_IO(irq.data[1]);USB_IO(irq.data[1])=status;USB_DEVICE.cbi=USB_PIPE_WAIT;
    USB_IO(fifo_address_low) |= USB_PIPE_INTERRUPT_IN_BIT;USB_IO(fifo_control) |= USB_FIFO_WRITE;USB_IO(fifo_data)=0;USB_IO(fifo_data)=USB_DEVICE.status;
    USB_IO(fifo_control) &= USB_CLEAR_BITS8(USB_FIFO_WRITE);USB_IO(fifo_address_low) &= USB_CLEAR_BITS8(USB_PIPE_INTERRUPT_IN_BIT);USB_IO(endpoint_control[2]) |= USB_EP_IN_COMMIT;USB_IO(endpoint_control[2]) &= USB_CLEAR_BITS8(USB_EP_HOLD);USB_DEVICE.event_code.interrupt_in=USB_EVENT_NONE;
}
FN(native_usb_cbi_status_wait) void native_usb_cbi_status_wait(void)
{
    u32 event=USB_DEVICE.event_code.interrupt_in;
    if(event==USB_EVENT_IN_COMPLETE){USB_DEVICE.event_code.interrupt_in=USB_EVENT_NONE;USB_DEVICE.retries.interrupt_in=0;USB_DEVICE.bot_state=USB_COMMAND_IDLE;USB_DEVICE.cbi=USB_PIPE_IDLE;return;}
    if(event==USB_EVENT_IN_CHECK_HALT){USB_DEVICE.event_code.interrupt_in=USB_EVENT_NONE;if(USB_IO(endpoint_control[2]) & USB_EP_HALT)native_usb_halt3(4);return;}
    if(!(USB_IO(irq.data[0]) & USB_IRQ_IN_RETRY)){if(!(USB_IO(irq.data[1]) & USB_IRQ_OUT_RETRY))return;}
    USB_IO(irq.data[0]) = USB_IRQ_IN_RETRY;USB_IO(irq.data[1]) = USB_IRQ_OUT_RETRY;u32 retries=(u8)(USB_DEVICE.retries.interrupt_in+1);USB_DEVICE.retries.interrupt_in=retries;
    if(retries<=USB_ENDPOINT_RETRY_LIMIT)return;
    USB_DEVICE.event_code.interrupt_in=USB_EVENT_NONE;USB_DEVICE.retries.interrupt_in=0;USB_IO(pipe_reset) |= USB_PIPE_INTERRUPT_IN_BIT;USB_IO(endpoint_control[2]) &= USB_CLEAR_BITS8(USB_EP_IN_COMMIT);USB_IO(endpoint_control[2]) |= USB_EP_HOLD;
    USB_IO(endpoint_control[0]) |= USB_EP_HALT;USB_IO(endpoint_control[1]) |= USB_EP_HALT;USB_DEVICE.status=USB_RESULT_PHASE_ERROR;USB_DEVICE.ep_in=USB_PIPE_HALTED;USB_DEVICE.ep_out=USB_PIPE_HALTED;USB_DEVICE.cbi=USB_PIPE_START;
}
FN(native_usb_cbi_step) void native_usb_cbi_step(void)
{
    static void (*const callbacks[2])(void)={native_usb_cbi_status_start,native_usb_cbi_status_wait};
    u32 state=USB_DEVICE.cbi;
    if(state>USB_PIPE_WAIT){native_usb_halt3(3);state=USB_DEVICE.cbi;}
    /* Factory also indexes after the HALT continuation. Strict execution
     * requires state0/1 at this exact read; still-invalid continuation is
     * original out-of-table execution, separately preserved as prefix proof. */
    callbacks[state]();
}
