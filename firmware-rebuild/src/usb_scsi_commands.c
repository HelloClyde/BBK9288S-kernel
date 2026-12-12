#include "usb_transport_abi.h"
FN(native_usb_test_ready)
u32 native_usb_test_ready(void)
{
    BOT.device_bytes=0;if(native_usb_check(255))return 0;
    BOT.ready_count=(u8)(BOT.ready_count+1);
    if(BOT.ready_count>3){BOT.ready_count=0;native_usb_sense_changed();}else native_usb_clear_sense();
    return 1;
}
FN(native_usb_request_sense)
u32 native_usb_request_sense(void)
{
    BOT.device_bytes=D8(0x1c0);if(native_usb_check(1))return 0;
    BOT.data_pointer=(u32)BOT.data;for(unsigned i=0;i<18;++i)BOT.data[i]=0;
    BOT.data[0]=0x70;BOT.data[7]=10;BOT.data[2]=D8(0x1c8);BOT.data[12]=D8(0x1c9);BOT.data[13]=D8(0x1ca);
    if(BOT.device_bytes>18)BOT.device_bytes=18;native_usb_clear_sense();return 1;
}
FN(native_usb_inquiry)
u32 native_usb_inquiry(void)
{
    BOT.device_bytes=D8(0x1c0);if(native_usb_check(1))return 0;
    BOT.data_pointer=(u32)native_usb_inquiry_data;if(BOT.device_bytes>36)BOT.device_bytes=36;
    native_usb_clear_sense();return 1;
}
FN(native_usb_read_capacity)
u32 native_usb_read_capacity(void)
{
    BOT.device_bytes=8;if(native_usb_check(1))return 0;BOT.data_pointer=(u32)BOT.data;
    u32 value=BOT.last_lba;BOT.data[0]=value>>24;BOT.data[1]=value>>16;BOT.data[2]=value>>8;BOT.data[3]=(u8)BOT.last_lba;
    value=BOT.sector_bytes;BOT.data[4]=value>>24;BOT.data[5]=value>>16;BOT.data[6]=value>>8;BOT.data[7]=(u8)BOT.sector_bytes;
    native_usb_clear_sense();return 1;
}
FN(native_usb_read_format_capacities)
u32 native_usb_read_format_capacities(void)
{
    BOT.device_bytes=cdb_count();if(native_usb_check(1))return 0;BOT.data_pointer=(u32)BOT.data;
    BOT.data[0]=0;BOT.data[1]=0;BOT.data[2]=0;BOT.data[3]=16;
    u32 blocks=BOT.last_lba+1;u8 a=blocks>>24,b=blocks>>16,c=blocks>>8,d=blocks;
    BOT.data[4]=a;BOT.data[5]=b;BOT.data[6]=c;BOT.data[7]=d;BOT.data[8]=3;
    u32 bytes=BOT.sector_bytes;u8 e=bytes>>16,f=bytes>>8,g=(u8)BOT.sector_bytes;
    BOT.data[9]=e;BOT.data[10]=f;BOT.data[11]=g;BOT.data[12]=a;BOT.data[13]=b;BOT.data[14]=c;BOT.data[15]=d;
    BOT.data[16]=0;BOT.data[17]=e;BOT.data[18]=f;BOT.data[19]=g;
    if(BOT.device_bytes>20)BOT.device_bytes=20;native_usb_clear_sense();return 1;
}
FN(native_usb_mode_select)
u32 native_usb_mode_select(void)
{
    BOT.device_bytes=cdb_count();if(native_usb_check(0))return 0;
    if(D8(0x1bd)&1){native_usb_sense_field();return 0;}
    BOT.data_pointer=(u32)BOT.data;return 1;
}
FN(native_usb_prevent_allow)
u32 native_usb_prevent_allow(void)
{BOT.device_bytes=0;if(!native_usb_check(255))native_usb_sense_field();return 0;}
FN(native_usb_unknown_command)
u32 native_usb_unknown_command(void)
{
    BOT.device_bytes=0;if(!(BOT.media_flags&1))native_usb_sense_opcode();
    else{BOT.media_flags&=0xfe;native_usb_sense_reset();}return 0;
}
FN(native_usb_read10)
u32 native_usb_read10(void)
{
    u32 count=cdb_count();BOT.device_bytes=count*BOT.sector_bytes;if(native_usb_check(1))return 0;
    BOT.lba=cdb_lba();if(BOT.last_lba<BOT.lba+count-1){native_usb_sense_lba();return 0;}
    native_usb_clear_sense();if(BOT.device_bytes){BOT.io_flags|=0x80;
        if(native_usb_raw_read(native_usb_storage_device,BOT.lba,count,(u32)&native_usb_device_ram[0x1cc]))native_usb_backend_diagnostic(0x28);}
    return 1;
}
FN(native_usb_write10)
u32 native_usb_write10(void)
{
    u32 count=cdb_count();BOT.device_bytes=count*BOT.sector_bytes;if(native_usb_check(0))return 0;
    BOT.lba=cdb_lba();if(BOT.last_lba<BOT.lba+count-1){native_usb_sense_lba();return 0;}
    native_usb_clear_sense();if(BOT.device_bytes){S32(8)=BOT.lba;S32(12)=count;BOT.io_flags|=0x80;}return 1;
}
FN(native_usb_seek10)
u32 native_usb_seek10(void)
{
    BOT.device_bytes=0;if(native_usb_check(255))return 0;BOT.lba=cdb_lba();
    if(BOT.last_lba<BOT.lba){native_usb_sense_lba();return 0;}native_usb_clear_sense();return 1;
}
FN(native_usb_verify10)
u32 native_usb_verify10(void)
{
    BOT.device_bytes=0;if(native_usb_check(255))return 0;BOT.lba=cdb_lba();
    if(BOT.last_lba<BOT.lba+cdb_count()-1){native_usb_sense_lba();return 0;}
    if(D8(0x1bd)&2){native_usb_sense_field();return 0;}native_usb_clear_sense();return 1;
}
FN(native_usb_start_stop)
u32 native_usb_start_stop(void)
{
    BOT.device_bytes=0;if(native_usb_check(255))return 0;
    if(D8(0x1c0)&2){native_usb_sense_field();return 0;}native_usb_clear_sense();return 1;
}
