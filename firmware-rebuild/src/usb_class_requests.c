#include "usb_transport_abi.h"
FN(native_usb_bot_reset_request)
u32 native_usb_bot_reset_request(void)
{
    if((P8(0x30)&0x80)||(P8(0x30)&31)!=1||D8(0x54)!=2||P8(0x33)||P8(0x32)||P8(0x35)||P8(0x37)||P8(0x36)||P8(0x34)||D8(0x69))return 1;
    native_usb_bot_init();reset_bulk_pipes();return 0;
}
FN(native_usb_adsc_request)
u32 native_usb_adsc_request(void)
{
    if((P8(0x30)&0x80)||(P8(0x30)&31)!=1||D8(0x54)!=2||P8(0x33)||P8(0x32)||P8(0x35)||P8(0x37)||P8(0x36)!=12||P8(0x34)||D8(0x69)!=1)return 1;
    P8(0x42)&=0xbf;P8(0x26)|=4;D16(0x74)=12;D16(0x72)=12;D32(0x6c)=(u32)&native_usb_device_ram[0x7c];return 0;
}
FN(native_usb_class_request)
u32 native_usb_class_request(void)
{switch(P8(0x31)){case 0:return native_usb_adsc_request();case 255:return native_usb_bot_reset_request();case 254:return native_usb_get_max_lun();default:return 1;}}
FN(native_usb_send_diagnostic)
u32 native_usb_send_diagnostic(void)
{
    if(D8(0x1bd)!=4){native_usb_sense_opcode();return 0;}
    for(unsigned i=0x1be;i<=0x1c7;++i)if(D8(i)!=255){native_usb_sense_opcode();return 0;}
    native_usb_bot_init();reset_bulk_pipes();native_usb_clear_sense();return 1;
}
