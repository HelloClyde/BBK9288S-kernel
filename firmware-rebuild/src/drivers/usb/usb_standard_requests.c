#include "native_usb_endpoint_bits.h"
#include "native_usb_device_flags.h"
#include "native_usb_states.h"
#include "usb_control_abi.h"
FN(native_usb_get_status) u32 native_usb_get_status(void)
{
    if(!USB_DEVICE.configuration)return 1;if(!(USB_IO(setup.request_type)&USB_SETUP_IN))return 1;
    u32 recipient=USB_IO(setup.request_type)&USB_RECIPIENT_MASK;
    if(recipient==USB_TO_DEVICE){
        if(USB_IO(setup.value_high)||USB_IO(setup.value_low)||USB_IO(setup.index_high)||USB_IO(setup.index_low)||USB_IO(setup.length_high))return 1;
        u32 len=USB_IO(setup.length_low);if(len!=2)return 1;
        USB_DEVICE.control_reply[0]=((USB_DEVICE.flags>>USB_EP0_REMOTE_WAKE_SHIFT)<<1)+1;USB_DEVICE.control_reply[1]=0;USB_DEVICE.control_count=len;USB_DEVICE.control_remaining=len;USB_DEVICE.control_pointer=(u32)&USB_DEVICE.control_reply[0];return 0;
    }
    if(recipient==USB_TO_INTERFACE){
        if(USB_DEVICE.configuration==USB_ADDRESSED_STATE)return 1;
        if(USB_IO(setup.value_high)||USB_IO(setup.value_low)||USB_IO(setup.index_high)||USB_IO(setup.index_low)||USB_IO(setup.length_high))return 1;
        u32 len=USB_IO(setup.length_low);if(len!=2)return 1;
        USB_DEVICE.control_reply[1]=0;USB_DEVICE.control_reply[0]=0;USB_DEVICE.control_count=len;USB_DEVICE.control_remaining=len;USB_DEVICE.control_pointer=(u32)&USB_DEVICE.control_reply[0];return 0;
    }
    if(recipient!=USB_TO_ENDPOINT)return 1;
    if(USB_IO(setup.value_high)||USB_IO(setup.value_low)||USB_IO(setup.index_high)||USB_IO(setup.length_high)||USB_IO(setup.length_low)!=2)return 1;
    if(USB_IO(setup.index_low)==0){
        u32 halt=1;if(!(USB_IO(ep0_in) & USB_EP_HALT)){if(!(USB_IO(ep0_out) & USB_EP_HALT))halt=0;}
        USB_DEVICE.control_reply[0]=halt;USB_DEVICE.control_reply[1]=0;USB_DEVICE.control_count=2;USB_DEVICE.control_remaining=2;USB_DEVICE.control_pointer=(u32)&USB_DEVICE.control_reply[0];return 0;
    }
    if(USB_DEVICE.configuration==USB_ADDRESSED_STATE)return 1;
    u32 result=1,low=USB_DEVICE.control_reply[0],high=USB_DEVICE.control_reply[1],remaining=USB_DEVICE.control_count,total=USB_DEVICE.control_remaining,ptr=USB_DEVICE.control_pointer;
    for(u32 i=0;i<=2;i++){
        u32 ep=USB_IO(setup.index_low);if(ep!=USB_DEVICE.endpoint_address[i])continue;
        if(i<=2){low=(USB_IO(endpoint_control[i]) & USB_EP_HALT)!=0;high=0;}
        remaining=2;total=2;ptr=(u32)&USB_DEVICE.control_reply[0];result=0;
    }
    USB_DEVICE.control_pointer=ptr;USB_DEVICE.control_remaining=total;USB_DEVICE.control_count=remaining;USB_DEVICE.control_reply[1]=high;USB_DEVICE.control_reply[0]=low;return result;
}
FN(native_usb_clear_feature) u32 native_usb_clear_feature(void)
{
    if(!USB_DEVICE.configuration)return 1;if(USB_IO(setup.request_type)&USB_SETUP_IN)return 1;u32 recipient=USB_IO(setup.request_type)&USB_RECIPIENT_MASK;
    if(recipient==USB_TO_DEVICE){
        if(USB_IO(setup.value_high))return 1;
        if(USB_IO(setup.value_low)==USB_REMOTE_WAKEUP){
            if(USB_IO(setup.index_high)||USB_IO(setup.index_low)||USB_IO(setup.length_high)||USB_IO(setup.length_low))return 1;
            if(!(USB_CONFIG_BYTE(attributes)&USB_CONFIG_CAN_WAKE))return 1;USB_DEVICE.flags&=USB_CLEAR_BITS8(USB_EP0_REMOTE_WAKE);return 0;
        }
        if(USB_IO(setup.value_low)==USB_TEST_MODE)return 1;return 1;
    }
    if(recipient!=USB_TO_ENDPOINT)return 1;
    if(USB_IO(setup.value_high)||USB_IO(setup.value_low)||USB_IO(setup.index_high)||USB_IO(setup.length_high))return 1;
    u32 length=USB_IO(setup.length_low);if(length)return 1;if(!USB_IO(setup.index_low))return 1;if(USB_DEVICE.configuration==USB_ADDRESSED_STATE)return 1;
    u32 result=1,command=USB_DEVICE.bot_state,in=USB_DEVICE.ep_in,flags=BOT.io_flags,out=USB_DEVICE.ep_out,cbi=USB_DEVICE.cbi,high=USB_DEVICE.control_reply[1],remaining=USB_DEVICE.control_count,total=USB_DEVICE.control_remaining,ptr=USB_DEVICE.control_pointer;
    for(u32 i=length;i<=2;i++){
        u32 ep=USB_IO(setup.index_low);if(ep!=USB_DEVICE.endpoint_address[i])continue;
        if(i==0){
            USB_IO(endpoint_control[0]) |= USB_EP_RESTART;if(USB_IO(endpoint_control[0]) & USB_EP_HALT){USB_IO(pipe_reset) |= USB_PIPE_BULK_IN_BIT;if(command!=USB_COMMAND_RECOVERY){USB_IO(endpoint_control[0]) &= USB_CLEAR_BITS8(USB_EP_HALT);in=USB_PIPE_IDLE;if(command==USB_COMMAND_DATA){command=USB_COMMAND_STATUS;flags|=USB_BOT_TRANSFER_COMPLETE;}}}
        }else if(i==1){
            USB_IO(endpoint_control[1]) |= USB_EP_RESTART;if(USB_IO(endpoint_control[1]) & USB_EP_HALT){USB_IO(pipe_reset) |= USB_PIPE_BULK_OUT_BIT;if(command!=USB_COMMAND_RECOVERY){USB_IO(endpoint_control[1]) &= USB_CLEAR_BITS8(USB_EP_HALT);out=USB_PIPE_IDLE;if(command==USB_COMMAND_DATA){command=USB_COMMAND_STATUS;flags|=USB_BOT_TRANSFER_COMPLETE;}}}
        }else{
            USB_IO(endpoint_control[2]) |= USB_EP_RESTART;if(USB_IO(endpoint_control[2]) & USB_EP_HALT){USB_IO(pipe_reset) |= USB_PIPE_INTERRUPT_IN_BIT;if(command!=USB_COMMAND_RECOVERY){USB_IO(endpoint_control[2]) &= USB_CLEAR_BITS8(USB_EP_HALT);cbi=USB_PIPE_IDLE;}}
        }
        high=0;remaining=2;total=2;ptr=(u32)&USB_DEVICE.control_reply[0];result=0;
    }
    USB_DEVICE.control_pointer=ptr;USB_DEVICE.control_remaining=total;USB_DEVICE.control_count=remaining;USB_DEVICE.control_reply[1]=high;USB_DEVICE.cbi=cbi;USB_DEVICE.ep_out=out;BOT.io_flags=flags;USB_DEVICE.ep_in=in;USB_DEVICE.bot_state=command;return result;
}
FN(native_usb_set_feature) u32 native_usb_set_feature(void)
{
    if(USB_IO(setup.request_type)&USB_SETUP_IN)return 1;u32 recipient=USB_IO(setup.request_type)&USB_RECIPIENT_MASK;
    if(recipient==USB_TO_DEVICE){
        if(USB_IO(setup.value_high))return 1;
        if(USB_IO(setup.value_low)==USB_REMOTE_WAKEUP){
            if(!USB_DEVICE.configuration)return 1;if(USB_IO(setup.index_high)||USB_IO(setup.index_low)||USB_IO(setup.length_high)||USB_IO(setup.length_low))return 1;
            if(!(USB_CONFIG_BYTE(attributes)&USB_CONFIG_CAN_WAKE))return 1;USB_DEVICE.flags|=USB_EP0_REMOTE_WAKE;return 0;
        }
        if(USB_IO(setup.value_low)==USB_TEST_MODE)return 1;return 1;
    }
    if(recipient!=USB_TO_ENDPOINT)return 1;u32 state=USB_DEVICE.configuration;if(!state)return 1;
    if(USB_IO(setup.value_high)||USB_IO(setup.value_low)||USB_IO(setup.index_high)||USB_IO(setup.length_high))return 1;
    u32 length=USB_IO(setup.length_low);if(length)return 1;
    if(!USB_IO(setup.index_low))return 1;if(state==USB_ADDRESSED_STATE)return 1;u32 result=1;
    for(u32 i=length;i<=2;i++){
        u32 ep=USB_IO(setup.index_low);if(ep!=USB_DEVICE.endpoint_address[i])continue;
        if(!(USB_IO(endpoint_control[i]) & USB_EP_HALT)){USB_IO(endpoint_control[i]) |= USB_EP_HALT;USB_DEVICE.data_state[i]=USB_PIPE_HALTED;}result=0;
    }return result;
}
FN(native_usb_set_address) u32 native_usb_set_address(void)
{
    if(USB_DEVICE.configuration==USB_CONFIGURED_STATE)return 1;if(USB_IO(setup.request_type)&USB_SETUP_IN)return 1;if(USB_IO(setup.request_type)&USB_RECIPIENT_MASK)return 1;
    if(USB_IO(setup.value_high)||USB_IO(setup.index_high)||USB_IO(setup.index_low)||USB_IO(setup.length_high)||USB_IO(setup.length_low))return 1;
    if((signed char)USB_IO(setup.value_low)<0)return 1;USB_DEVICE.flags|=USB_EP0_APPLY_ADDRESS;return 0;
}
FN(native_usb_get_descriptor) u32 native_usb_get_descriptor(void)
{
    if(!(USB_IO(setup.request_type)&USB_SETUP_IN))return 1;if(USB_IO(setup.request_type)&USB_RECIPIENT_MASK)return 1;u32 type=USB_IO(setup.value_high),size;
    if(type==USB_DESC_DEVICE){
        if(USB_IO(setup.value_low)||USB_IO(setup.index_high)||USB_IO(setup.index_low))return 1;if(!USB_DEVICE.control_offset)return 0;
        USB_DEVICE.control_pointer=USB_DEVICE.device_index;size=USB_DEVICE_DESCRIPTOR_BYTE(length);
    }else if(type==USB_DESC_CONFIGURATION){
        if(USB_IO(setup.value_low)||USB_IO(setup.index_high)||USB_IO(setup.index_low))return 1;if(!USB_DEVICE.control_offset)return 0;
        USB_DEVICE.control_pointer=USB_DEVICE.config_index;u32 hi=USB_CONFIG_BYTE(total_high);size=USB_CONFIG_BYTE(total_low)+(hi<<8);
    }else if(type==USB_DESC_STRING){
        if(USB_IO(setup.value_low)>USB_STRING_COUNT)return 1;
        if(!USB_DEVICE.control_offset)return 0;
        u32 index=USB_IO(setup.value_low);
        USB_DEVICE.control_pointer=USB_STRING_INDEX(index);
        index=USB_IO(setup.value_low);
        size=USB_STRING_BYTE(usb_string_address(index),length);
    }else return 1;
    USB_DEVICE.control_remaining=size;u32 host=USB_DEVICE.control_offset;if(host<(u16)size)USB_DEVICE.control_remaining=USB_DEVICE.control_offset;
    USB_DEVICE.control_count=USB_DEVICE.control_remaining;USB_DEVICE.flags|=USB_EP0_USE_DESCRIPTOR;return 0;
}
FN(native_usb_get_configuration) u32 native_usb_get_configuration(void)
{
    if(!(USB_IO(setup.request_type)&USB_SETUP_IN))return 1;if(USB_IO(setup.request_type)&USB_RECIPIENT_MASK)return 1;if(!USB_DEVICE.configuration)return 1;
    if(USB_IO(setup.value_high)||USB_IO(setup.value_low)||USB_IO(setup.index_high)||USB_IO(setup.index_low)||USB_IO(setup.length_high)||USB_IO(setup.length_low)!=1)return 1;
    USB_DEVICE.control_reply[0]=USB_DEVICE.configuration==USB_CONFIGURED_STATE;USB_DEVICE.control_count=1;USB_DEVICE.control_remaining=1;USB_DEVICE.control_pointer=(u32)&USB_DEVICE.control_reply[0];return 0;
}
FN(native_usb_set_configuration) u32 native_usb_set_configuration(void)
{
    if(USB_IO(setup.request_type)&USB_SETUP_IN)return 1;if(USB_IO(setup.request_type)&USB_RECIPIENT_MASK)return 1;if(!USB_DEVICE.configuration)return 1;
    if(USB_IO(setup.value_high)||USB_IO(setup.index_high)||USB_IO(setup.index_low)||USB_IO(setup.length_high)||USB_IO(setup.length_low)||USB_IO(setup.value_low)>1)return 1;
    if(USB_IO(setup.value_low)){USB_DEVICE.configuration=USB_CONFIGURED_STATE;USB_DEVICE.alternate=0;native_usb_configure_endpoints(0);}
    else{USB_DEVICE.configuration=USB_ADDRESSED_STATE;USB_IO(endpoint[0].address) &= USB_CLEAR_BITS8(USB_EP_ENABLE);USB_IO(endpoint[1].address) &= USB_CLEAR_BITS8(USB_EP_ENABLE);USB_IO(endpoint[2].address) &= USB_CLEAR_BITS8(USB_EP_ENABLE);}return 0;
}
FN(native_usb_get_interface) u32 native_usb_get_interface(void)
{
    if(!(USB_IO(setup.request_type)&USB_SETUP_IN))return 1;if((USB_IO(setup.request_type)&USB_RECIPIENT_MASK)!=USB_TO_INTERFACE)return 1;if(USB_DEVICE.configuration!=USB_CONFIGURED_STATE)return 1;
    if(USB_IO(setup.value_high)||USB_IO(setup.value_low)||USB_IO(setup.index_high)||USB_IO(setup.length_high)||USB_IO(setup.length_low)!=1)return 1;
    u32 index=USB_IO(setup.index_low);if(index)return 1;USB_DEVICE.control_reply[0]=USB_DEVICE.alternate;USB_DEVICE.control_count=1;USB_DEVICE.control_remaining=1;USB_DEVICE.control_pointer=(u32)&USB_DEVICE.control_reply[0];return index;
}
FN(native_usb_set_interface) u32 native_usb_set_interface(void)
{
    if(USB_IO(setup.request_type)&USB_SETUP_IN)return 1;if((USB_IO(setup.request_type)&USB_RECIPIENT_MASK)!=USB_TO_INTERFACE)return 1;if(USB_DEVICE.configuration!=USB_CONFIGURED_STATE)return 1;
    if(USB_IO(setup.value_high)||USB_IO(setup.index_high)||USB_IO(setup.length_high)||USB_IO(setup.length_low)||USB_IO(setup.index_low))return 1;
    u32 alt=USB_IO(setup.value_low);if(alt)return 1;USB_DEVICE.alternate=USB_IO(setup.value_low);u32 reread=USB_IO(setup.value_low);native_usb_configure_endpoints((u8)reread);return alt;
}
FN(native_usb_reject_request) u32 native_usb_reject_request(void){return 1;}
FN(native_usb_standard_request) u32 native_usb_standard_request(void)
{
    if(USB_IO(setup.request)>USB_REQ_SYNCH_FRAME)return native_usb_reject_request();
    switch(USB_IO(setup.request)){
        case USB_REQ_GET_STATUS:return native_usb_get_status();case USB_REQ_CLEAR_FEATURE:return native_usb_clear_feature();case USB_REQ_SET_FEATURE:return native_usb_set_feature();
        case USB_REQ_SET_ADDRESS:return native_usb_set_address();case USB_REQ_GET_DESCRIPTOR:return native_usb_get_descriptor();case USB_REQ_GET_CONFIGURATION:return native_usb_get_configuration();
        case USB_REQ_SET_CONFIGURATION:return native_usb_set_configuration();case USB_REQ_GET_INTERFACE:return native_usb_get_interface();case USB_REQ_SET_INTERFACE:return native_usb_set_interface();
        default:return native_usb_reject_request();
    }
}
FN(native_usb_vendor_out) u32 native_usb_vendor_out(void)
{
    if(USB_IO(setup.request_type)&USB_SETUP_IN)return 1;if(USB_IO(setup.request_type)&USB_RECIPIENT_MASK)return 1;if(USB_DEVICE.configuration!=USB_CONFIGURED_STATE)return 1;
    if(USB_IO(setup.value_high)||USB_IO(setup.value_low)||USB_IO(setup.index_high)||USB_IO(setup.index_low))return 1;
    if(USB_IO(setup.length_high)>1)return 1;if(USB_IO(setup.length_high)==1&&USB_IO(setup.length_low))return 1;
    u32 hi=USB_IO(setup.length_high),lo=USB_IO(setup.length_low);USB_DEVICE.control_remaining=(hi<<8)|lo;USB_DEVICE.control_count=(hi<<8)|lo;USB_DEVICE.control_pointer=(u32)&USB_DEVICE.control_reply[0];return 0;
}
FN(native_usb_vendor_in) u32 native_usb_vendor_in(void)
{
    if(!(USB_IO(setup.request_type)&USB_SETUP_IN))return 1;if(USB_IO(setup.request_type)&USB_RECIPIENT_MASK)return 1;if(USB_DEVICE.configuration!=USB_CONFIGURED_STATE)return 1;
    if(USB_IO(setup.value_high)||USB_IO(setup.value_low)||USB_IO(setup.index_high)||USB_IO(setup.index_low))return 1;
    if(USB_IO(setup.length_high)>1)return 1;if(USB_IO(setup.length_high)==1&&USB_IO(setup.length_low))return 1;
    u32 hi=USB_IO(setup.length_high),lo=USB_IO(setup.length_low);USB_DEVICE.control_remaining=(hi<<8)|lo;USB_DEVICE.control_count=(hi<<8)|lo;USB_DEVICE.control_pointer=(u32)&USB_DEVICE.control_reply[0];return 0;
}
FN(native_usb_vendor_request) u32 native_usb_vendor_request(void)
{u32 req=USB_IO(setup.request);if(req==USB_REQ_VENDOR_OUT)return native_usb_vendor_out();if(req==USB_REQ_VENDOR_IN)return native_usb_vendor_in();return 1;}
