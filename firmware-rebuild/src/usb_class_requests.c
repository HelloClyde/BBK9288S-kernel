#include "native_usb_setup.h"
#include "usb_transport_abi.h"
FN(native_usb_bot_reset_request)
u32 native_usb_bot_reset_request(void)
{
    if((USB_IO(setup.request_type)&USB_SETUP_IN)||(USB_IO(setup.request_type)&USB_RECIPIENT_MASK)!=USB_TO_INTERFACE||USB_DEVICE.configuration!=USB_CONFIGURED_STATE||USB_IO(setup.value_high)||USB_IO(setup.value_low)||USB_IO(setup.index_high)||USB_IO(setup.length_high)||USB_IO(setup.length_low)||USB_IO(setup.index_low)||USB_DEVICE.interface_no)return 1;
    native_usb_bot_init();reset_bulk_pipes();return 0;
}
FN(native_usb_adsc_request)
u32 native_usb_adsc_request(void)
{
    if((USB_IO(setup.request_type)&USB_SETUP_IN)||(USB_IO(setup.request_type)&USB_RECIPIENT_MASK)!=USB_TO_INTERFACE||USB_DEVICE.configuration!=USB_CONFIGURED_STATE||USB_IO(setup.value_high)||USB_IO(setup.value_low)||USB_IO(setup.index_high)||USB_IO(setup.length_high)||USB_IO(setup.length_low)!=USB_CBI_COMMAND_BYTES||USB_IO(setup.index_low)||USB_DEVICE.interface_no!=USB_CBI_INTERFACE)return 1;
    USB_IO(endpoint_control[2])&=0xbf;USB_IO(pipe_reset)|=4;USB_DEVICE.control_count=USB_CBI_COMMAND_BYTES;USB_DEVICE.control_remaining=USB_CBI_COMMAND_BYTES;USB_DEVICE.control_pointer=(u32)&USB_DEVICE.control_reply[0];return 0;
}
FN(native_usb_class_request)
u32 native_usb_class_request(void)
{switch(USB_IO(setup.request)){case USB_REQ_ADSC:return native_usb_adsc_request();case USB_REQ_BOT_RESET:return native_usb_bot_reset_request();case USB_REQ_GET_MAX_LUN:return native_usb_get_max_lun();default:return 1;}}
FN(native_usb_send_diagnostic)
u32 native_usb_send_diagnostic(void)
{
    if(USB_DEVICE.command.cdb[1]!=USB_DIAG_SELF_TEST){native_usb_sense_opcode();return 0;}
    for(unsigned i=offsetof(UsbDeviceFields,command.cdb[2]);
        i<offsetof(UsbDeviceFields,command.cdb)+USB_CBI_COMMAND_BYTES;++i)
        if(USB_DEVICE.command.cdb[i- offsetof(UsbDeviceFields,command.cdb)]!=255){native_usb_sense_opcode();return 0;}
    native_usb_bot_init();reset_bulk_pipes();native_usb_clear_sense();return 1;
}
