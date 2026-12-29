#include "native_usb_endpoint_bits.h"
#include "native_usb_device_flags.h"
#include "native_usb_endpoint_event.h"
#include "native_usb_bot_flags.h"
#include "native_usb_commands.h"
#include "native_usb_command_result.h"
#include "usb_control_abi.h"
FN(native_usb_ep0_setup) void native_usb_ep0_setup(void)
{
    USB_DEVICE.flags&=USB_CLEAR_BITS8(USB_EP0_SETUP_PENDING | USB_EP0_RESET_COMPLETE);USB_IO(sequence) |= USB_SEQUENCE_CONTROL;USB_IO(ep0_in) &= USB_CLEAR_BITS8(USB_EP_IN_COMMIT);u32 event=USB_IO(irq.ep0);USB_IO(irq.ep0)=event;USB_IO(mask.ep0) |= USB_IRQ_IN_COMPLETE;USB_IO(irq.summary)=1;
    if(USB_IO(setup.request_type)&USB_SETUP_IN)USB_IO(ep0_command) |= USB_EP0_DIRECTION_IN;else USB_IO(ep0_command) &= USB_CLEAR_BITS8(USB_EP0_DIRECTION_IN);
    u32 hi=USB_IO(setup.length_high),lo=USB_IO(setup.length_low);USB_DEVICE.control_offset=(hi<<8)|lo;
    u32 type=USB_IO(setup.request_type)&USB_SETUP_TYPE_MASK,result=1;
    if(type==USB_SETUP_STANDARD)result=native_usb_standard_request();else if(type==USB_SETUP_CLASS)result=native_usb_class_request();else if(type==USB_SETUP_VENDOR)result=native_usb_vendor_request();
    u32 state;
    if(result){ep0_stall();state=USB_EP0_IDLE;}
    else if(!USB_DEVICE.control_offset)state=USB_EP0_STATUS_START;
    else if(USB_IO(ep0_command) & USB_EP0_DIRECTION_IN)state=USB_EP0_IN_START;
    else{USB_IO(ep0_out) &= USB_CLEAR_BITS8(USB_EP_HOLD);state=USB_EP0_OUT_READ;}
    USB_DEVICE.ep0=state;
}
FN(native_usb_ep0_in_start) void native_usb_ep0_in_start(void)
{
    u32 flags=USB_DEVICE.flags;
    if(flags&USB_EP0_USE_DESCRIPTOR){
        USB_DEVICE.flags=flags&USB_CLEAR_BITS8(USB_EP0_USE_DESCRIPTOR);USB_IO(mask.ep0) &= USB_CLEAR_BITS8(USB_IRQ_IN_COMPLETE);
        USB_IO(descriptor_high)=USB_DEVICE.control_pointer>>8;USB_IO(descriptor_low)=USB_LOW_BYTE(control_pointer);USB_IO(ep0_count_high)=USB_DEVICE.control_count>>8;USB_IO(ep0_count_low)=USB_LOW_BYTE(control_count);USB_IO(ep0_command) |= USB_EP0_DESCRIPTOR_START;
    }else if(USB_DEVICE.control_count>=USB_DEVICE.max_packet){
        USB_IO(fifo_address_low)=0;USB_IO(fifo_control) |= USB_FIFO_WRITE;u32 n=USB_DEVICE.max_packet;
        while(n--){u32 ptr=USB_DEVICE.control_pointer;u32 byte=B8(ptr++);USB_IO(fifo_data)=byte;USB_DEVICE.control_pointer=ptr;}
        USB_IO(fifo_control) &= USB_CLEAR_BITS8(USB_FIFO_WRITE);u32 max=USB_DEVICE.max_packet;USB_DEVICE.control_count=USB_DEVICE.control_count-max;
    }else{
        USB_IO(fifo_address_low)=0;USB_IO(fifo_control) |= USB_FIFO_WRITE;u32 n=USB_DEVICE.control_count;
        while(n--){u32 ptr=USB_DEVICE.control_pointer;u32 byte=B8(ptr++);USB_IO(fifo_data)=byte;USB_DEVICE.control_pointer=ptr;}
        USB_IO(fifo_control) &= USB_CLEAR_BITS8(USB_FIFO_WRITE);USB_DEVICE.control_count=0;USB_IO(ep0_in) |= USB_EP_IN_COMMIT;
    }
    USB_DEVICE.ep0=USB_EP0_IN_WAIT;USB_DEVICE.event_code.control=USB_EVENT_NONE;USB_IO(ep0_in) &= USB_CLEAR_BITS8(USB_EP_HOLD);
}
FN(native_usb_ep0_in_wait) void native_usb_ep0_in_wait(void)
{
    u32 event=USB_DEVICE.event_code.control;
    if(event==USB_EVENT_IN_COMPLETE){
        USB_DEVICE.event_code.control=USB_EVENT_NONE;USB_DEVICE.retries.control=0;
        if(USB_DEVICE.control_count){USB_DEVICE.ep0=USB_EP0_IN_START;return;}
        u32 host=USB_DEVICE.control_offset,total=USB_DEVICE.control_remaining;if(host==total){USB_DEVICE.ep0=USB_EP0_STATUS_START;return;}
        u32 len=USB_DEVICE.control_remaining,mask=(u32)USB_DEVICE.max_packet-1;if(len&mask){USB_DEVICE.ep0=USB_EP0_STATUS_START;return;}
        USB_IO(ep0_in) |= USB_EP_IN_COMMIT;return;
    }
    if(event==USB_EVENT_IN_CHECK_HALT){USB_DEVICE.event_code.control=USB_EVENT_NONE;if(USB_IO(ep0_in) & USB_EP_HALT)native_usb_halt3(7);return;}
    if(USB_DEVICE.event_code.control==USB_EVENT_CONTROL_COUNT){
        u32 hi=USB_IO(ep0_count_high),lo=USB_IO(ep0_count_low);USB_DEVICE.control_count=(hi<<8)|lo;USB_DEVICE.retries.control=0;USB_IO(sequence) |= USB_SEQUENCE_CONTROL;
        u32 rem=USB_DEVICE.control_count,host=USB_DEVICE.control_offset;if(rem==host){ep0_stall();USB_DEVICE.ep0=USB_EP0_IDLE;}else USB_DEVICE.ep0=USB_EP0_STATUS_START;return;
    }
    if(USB_DEVICE.flags&USB_EP0_SETUP_PENDING){USB_DEVICE.ep0=USB_EP0_SETUP;return;}
    if(!(USB_IO(irq.ep0) & USB_IRQ_OUT_RETRY))return;USB_IO(irq.ep0) = USB_IRQ_OUT_RETRY;USB_DEVICE.retries.control=USB_DEVICE.retries.control+1;
    if(USB_DEVICE.retries.control<=USB_ENDPOINT_RETRY_LIMIT)return;USB_DEVICE.retries.control=0;USB_DEVICE.control_count=0;USB_IO(sequence) |= USB_SEQUENCE_CONTROL;USB_DEVICE.ep0=USB_EP0_STATUS_START;
}
FN(native_usb_ep0_out_wait) void native_usb_ep0_out_wait(void)
{
    u32 event=USB_DEVICE.event_code.control;
    if(event==USB_EVENT_OUT_READY){USB_DEVICE.event_code.control=USB_EVENT_NONE;USB_DEVICE.retries.control=0;USB_DEVICE.ep0=USB_EP0_OUT_READ;return;}
    if(event==USB_EVENT_OUT_CHECK_HALT){if(USB_IO(ep0_out) & USB_EP_HALT)native_usb_halt3(8);return;}
    if(USB_DEVICE.flags&USB_EP0_SETUP_PENDING){USB_DEVICE.ep0=USB_EP0_SETUP;return;}
    if(!(USB_IO(irq.ep0) & USB_IRQ_IN_RETRY))return;USB_IO(irq.ep0) = USB_IRQ_IN_RETRY;USB_DEVICE.retries.control=USB_DEVICE.retries.control+1;
    if(USB_DEVICE.retries.control<=USB_ENDPOINT_RETRY_LIMIT)return;USB_DEVICE.retries.control=0;USB_DEVICE.control_count=0;USB_IO(sequence) |= USB_SEQUENCE_CONTROL;USB_DEVICE.ep0=USB_EP0_STATUS_START;
}
FN(native_usb_ep0_out_read) void native_usb_ep0_out_read(void)
{
    USB_DEVICE.event_code.control=USB_EVENT_NONE;USB_IO(fifo_address_high)=0;u32 hi=USB_IO(fifo_count_high),lo=USB_IO(fifo_count_low),n=(hi<<8)|lo;
    if(!n){u32 rem=USB_DEVICE.control_count;if(!rem)USB_DEVICE.ep0=USB_EP0_STATUS_START;else if(USB_DEVICE.control_remaining==rem)USB_DEVICE.ep0=USB_EP0_OUT_WAIT;else USB_DEVICE.ep0=USB_EP0_COMMIT_OUT;return;}
    if(USB_DEVICE.control_count<n){ep0_stall();USB_DEVICE.ep0=USB_EP0_IDLE;return;}
    USB_IO(fifo_address_high)=0;USB_IO(fifo_control) |= USB_FIFO_READ;
    for(u32 i=0;i<n;i++){u32 ptr=USB_DEVICE.control_pointer;u32 byte=USB_IO(fifo_data);B8(ptr)=byte;USB_DEVICE.control_pointer=USB_DEVICE.control_pointer+1;}
    USB_IO(fifo_control) &= USB_CLEAR_BITS8(USB_FIFO_READ);u16 rem=USB_DEVICE.control_count-n;USB_DEVICE.control_count=rem;
    if(rem){USB_IO(ep0_out) &= USB_CLEAR_BITS8(USB_EP_HOLD);USB_DEVICE.ep0=USB_EP0_OUT_WAIT;}else USB_DEVICE.ep0=USB_EP0_COMMIT_OUT;
}
FN(native_usb_ep0_commit_out) void native_usb_ep0_commit_out(void)
{
    u32 request=USB_IO(setup.request);
    if(request==USB_REQ_ADSC){native_usb_ep0_command();return;}
    if(request==USB_REQ_VENDOR_OUT&&!USB_DEVICE.control_count){USB_DEVICE.ep0=USB_EP0_STATUS_START;return;}
    ep0_stall();USB_DEVICE.ep0=USB_EP0_IDLE;
}
FN(native_usb_ep0_command) void native_usb_ep0_command(void)
{
    if(USB_DEVICE.bot_state==USB_COMMAND_DATA){
        if(USB_DEVICE.control_reply[0]==USB_SCSI_SEND_DIAGNOSTIC&&USB_DEVICE.control_reply[1]==USB_DIAG_SELF_TEST){ep0_stall();USB_DEVICE.ep0=USB_EP0_IDLE;return;}
        USB_DEVICE.bot_state=USB_COMMAND_IDLE;USB_DEVICE.cbi=USB_PIPE_IDLE;
    }else if(USB_DEVICE.bot_state==USB_COMMAND_STATUS){USB_DEVICE.bot_state=USB_COMMAND_IDLE;USB_DEVICE.cbi=USB_PIPE_IDLE;}
    for(u32 i=0;i<USB_CBI_COMMAND_BYTES;i++)USB_DEVICE.command.cdb[i]=USB_DEVICE.control_reply[i];
    USB_DEVICE.command_flags|=USB_COMMAND_READY;USB_DEVICE.ep0=USB_EP0_STATUS_START;if(USB_DEVICE.status==USB_RESULT_FAILED){USB_IO(endpoint_control[0]) &= USB_CLEAR_BITS8(USB_EP_HALT);USB_IO(endpoint_control[1]) &= USB_CLEAR_BITS8(USB_EP_HALT);}
}
FN(native_usb_ep0_status_start) void native_usb_ep0_status_start(void)
{
    u32 value=USB_IO(irq.ep0);USB_IO(irq.ep0)=value;
    if(USB_IO(ep0_command) & USB_EP0_DIRECTION_IN){USB_IO(ep0_command) &= USB_CLEAR_BITS8(USB_EP0_DIRECTION_IN);USB_IO(ep0_out) &= USB_CLEAR_BITS8(USB_EP_HOLD);}
    else{
        u32 flags=USB_DEVICE.flags;if(flags&USB_EP0_APPLY_ADDRESS){USB_DEVICE.flags=flags&USB_CLEAR_BITS8(USB_EP0_APPLY_ADDRESS);USB_IO(device_address) |= USB_ADDRESS_ENABLE;}
        USB_IO(ep0_command) |= USB_EP0_DIRECTION_IN;USB_IO(ep0_in) &= USB_CLEAR_BITS8(USB_EP_HOLD);USB_IO(ep0_in) |= USB_EP_IN_COMMIT;
    }
    USB_DEVICE.event_code.control=USB_EVENT_NONE;USB_DEVICE.ep0=USB_EP0_STATUS_WAIT;
}
FN(native_usb_ep0_status_wait) void native_usb_ep0_status_wait(void)
{
    u32 event=USB_DEVICE.event_code.control;
    if(event==USB_EVENT_IN_COMPLETE||event==USB_EVENT_OUT_READY){
        USB_DEVICE.event_code.control=USB_EVENT_NONE;USB_DEVICE.retries.control=0;USB_IO(fifo_address_high)=0;u32 hi=USB_IO(fifo_count_high),lo=USB_IO(fifo_count_low);
        if((hi<<8)|lo){ep0_stall();USB_DEVICE.ep0=USB_EP0_IDLE;return;}
        u32 flags=USB_DEVICE.flags;if(flags&USB_EP0_APPLY_TEST_MODE){USB_DEVICE.flags=flags&USB_CLEAR_BITS8(USB_EP0_APPLY_TEST_MODE);native_usb_test_mode();}USB_DEVICE.ep0=USB_EP0_IDLE;return;
    }
    if(event==USB_EVENT_IN_CHECK_HALT||event==USB_EVENT_OUT_CHECK_HALT){USB_DEVICE.event_code.control=USB_EVENT_NONE;if(USB_IO(ep0_out) & USB_EP_HALT)native_usb_halt3(10);return;}
    if(USB_DEVICE.flags&USB_EP0_SETUP_PENDING){USB_DEVICE.ep0=USB_EP0_SETUP;return;}
    if(USB_IO(ep0_command) & USB_EP0_DIRECTION_IN){
        if(!(USB_IO(irq.ep0) & USB_IRQ_OUT_RETRY))return;USB_DEVICE.retries.control=0;USB_IO(ep0_command) &= USB_CLEAR_BITS8(USB_EP0_DIRECTION_IN);
        if(USB_DEVICE.control_offset&&!USB_DEVICE.control_count){USB_IO(ep0_out) &= USB_CLEAR_BITS8(USB_EP_HOLD);USB_DEVICE.ep0=USB_EP0_OUT_READ;}
        else{ep0_stall();USB_DEVICE.ep0=USB_EP0_IDLE;}
    }else{
        if(!(USB_IO(irq.ep0) & USB_IRQ_IN_RETRY))return;USB_DEVICE.retries.control=0;USB_IO(ep0_command) |= USB_EP0_DIRECTION_IN;
        if(USB_DEVICE.control_count){ep0_stall();USB_DEVICE.ep0=USB_EP0_IDLE;}
        else{USB_IO(ep0_in) &= USB_CLEAR_BITS8(USB_EP_HOLD);USB_IO(ep0_in) |= USB_EP_IN_COMMIT;USB_DEVICE.ep0=USB_EP0_IN_WAIT;}
    }
}
FN(native_usb_test_mode) __attribute__((noreturn)) void native_usb_test_mode(void)
{
    USB_IO(mask.summary)=0;USB_IO(mask.device)=0;USB_IO(mask.endpoint)=0;USB_IO(mask.transfer)=0;USB_IO(mask.bus)=0;
    if((USB_IO(control24)&4)||(USB_IO(control24)&2))USB_IO(control23)=(USB_IO(control23)&0xfc)|2;
    USB_IO(control21)&=0xbf;USB_IO(control21)|=128;USB_IO(control24)|=128;while(native_usb_vbus()){}
    USB_IO(control24)&=0x7f;USB_IO(control23)=(USB_IO(control23)&0xfc)|1;USB_IO(control23)&=0x7f;USB_IO(control21)&=0xfe;for(;;){}
}
FN(native_usb_ep0_step) void native_usb_ep0_step(void)
{
    switch(USB_DEVICE.ep0){
        case USB_EP0_SETUP:native_usb_ep0_setup();return;case USB_EP0_IN_START:native_usb_ep0_in_start();return;case USB_EP0_IN_WAIT:native_usb_ep0_in_wait();return;
        case USB_EP0_OUT_WAIT:native_usb_ep0_out_wait();return;case USB_EP0_OUT_READ:native_usb_ep0_out_read();return;case USB_EP0_COMMIT_OUT:native_usb_ep0_commit_out();return;
        case USB_EP0_STATUS_START:native_usb_ep0_status_start();return;case USB_EP0_STATUS_WAIT:native_usb_ep0_status_wait();return;
        default:native_usb_halt3(6);return;
    }
}
