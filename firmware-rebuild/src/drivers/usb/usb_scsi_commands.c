#include "native_usb_bot_flags.h"
#include "native_usb_scsi_records.h"
FN(native_usb_test_ready)
u32 native_usb_test_ready(void)
{
    BOT.device_bytes=0;if(native_usb_check(SCSI_NO_DATA))return 0;
    BOT.ready_count=(u8)(BOT.ready_count+1);
    if(BOT.ready_count>3){BOT.ready_count=0;native_usb_sense_changed();}else native_usb_clear_sense();
    return 1;
}
FN(native_usb_request_sense)
u32 native_usb_request_sense(void)
{
    BOT.device_bytes=USB_DEVICE.command.cdb[4];if(native_usb_check(SCSI_DATA_IN))return 0;
    BOT.data_pointer=(u32)BOT.data;for(unsigned i=0;i<sizeof(UsbScsiFixedSense);++i)BOT.data[i]=0;
    SCSI_BYTE(UsbScsiFixedSense,response)=0x70;
    SCSI_BYTE(UsbScsiFixedSense,additional_length)=sizeof(UsbScsiFixedSense)-offsetof(UsbScsiFixedSense,command_info);
    SCSI_BYTE(UsbScsiFixedSense,key)=USB_DEVICE.command.sense.key;
    SCSI_BYTE(UsbScsiFixedSense,asc)=USB_DEVICE.command.sense.asc;
    SCSI_BYTE(UsbScsiFixedSense,ascq)=USB_DEVICE.command.sense.ascq;
    if(BOT.device_bytes>sizeof(UsbScsiFixedSense))BOT.device_bytes=sizeof(UsbScsiFixedSense);native_usb_clear_sense();return 1;
}
FN(native_usb_inquiry)
u32 native_usb_inquiry(void)
{
    BOT.device_bytes=USB_DEVICE.command.cdb[4];if(native_usb_check(SCSI_DATA_IN))return 0;
    BOT.data_pointer=(u32)native_usb_inquiry_data;if(BOT.device_bytes>sizeof(UsbScsiInquiry))BOT.device_bytes=sizeof(UsbScsiInquiry);
    native_usb_clear_sense();return 1;
}
FN(native_usb_read_capacity)
u32 native_usb_read_capacity(void)
{
    BOT.device_bytes=sizeof(UsbScsiCapacity);if(native_usb_check(SCSI_DATA_IN))return 0;BOT.data_pointer=(u32)BOT.data;
    u32 value=BOT.last_lba;
    SCSI_BYTE(UsbScsiCapacity,last_lba[0])=value>>24;
    SCSI_BYTE(UsbScsiCapacity,last_lba[1])=value>>16;
    SCSI_BYTE(UsbScsiCapacity,last_lba[2])=value>>8;
    SCSI_BYTE(UsbScsiCapacity,last_lba[3])=(u8)BOT.last_lba;
    value=BOT.sector_bytes;
    SCSI_BYTE(UsbScsiCapacity,block_bytes[0])=value>>24;
    SCSI_BYTE(UsbScsiCapacity,block_bytes[1])=value>>16;
    SCSI_BYTE(UsbScsiCapacity,block_bytes[2])=value>>8;
    SCSI_BYTE(UsbScsiCapacity,block_bytes[3])=(u8)BOT.sector_bytes;
    native_usb_clear_sense();return 1;
}
FN(native_usb_read_format_capacities)
u32 native_usb_read_format_capacities(void)
{
    BOT.device_bytes=cdb_count();if(native_usb_check(SCSI_DATA_IN))return 0;BOT.data_pointer=(u32)BOT.data;
    SCSI_BYTE(UsbScsiFormats,reserved[0])=0;
    SCSI_BYTE(UsbScsiFormats,reserved[1])=0;
    SCSI_BYTE(UsbScsiFormats,reserved[2])=0;
    SCSI_BYTE(UsbScsiFormats,list_bytes)=2*sizeof(UsbScsiFormatDescriptor);
    u32 blocks=BOT.last_lba+1;u8 a=blocks>>24,b=blocks>>16,c=blocks>>8,d=blocks;
    SCSI_BYTE(UsbScsiFormats,current.blocks[0])=a;
    SCSI_BYTE(UsbScsiFormats,current.blocks[1])=b;
    SCSI_BYTE(UsbScsiFormats,current.blocks[2])=c;
    SCSI_BYTE(UsbScsiFormats,current.blocks[3])=d;
    SCSI_BYTE(UsbScsiFormats,current.code)=3;
    u32 bytes=BOT.sector_bytes;u8 e=bytes>>16,f=bytes>>8,g=(u8)BOT.sector_bytes;
    SCSI_BYTE(UsbScsiFormats,current.block_bytes[0])=e;
    SCSI_BYTE(UsbScsiFormats,current.block_bytes[1])=f;
    SCSI_BYTE(UsbScsiFormats,current.block_bytes[2])=g;
    SCSI_BYTE(UsbScsiFormats,alternate.blocks[0])=a;
    SCSI_BYTE(UsbScsiFormats,alternate.blocks[1])=b;
    SCSI_BYTE(UsbScsiFormats,alternate.blocks[2])=c;
    SCSI_BYTE(UsbScsiFormats,alternate.blocks[3])=d;
    SCSI_BYTE(UsbScsiFormats,alternate.code)=0;
    SCSI_BYTE(UsbScsiFormats,alternate.block_bytes[0])=e;
    SCSI_BYTE(UsbScsiFormats,alternate.block_bytes[1])=f;
    SCSI_BYTE(UsbScsiFormats,alternate.block_bytes[2])=g;
    if(BOT.device_bytes>sizeof(UsbScsiFormats))BOT.device_bytes=sizeof(UsbScsiFormats);native_usb_clear_sense();return 1;
}
FN(native_usb_mode_select)
u32 native_usb_mode_select(void)
{
    BOT.device_bytes=cdb_count();if(native_usb_check(SCSI_DATA_OUT))return 0;
    if(USB_DEVICE.command.cdb[1]&1){native_usb_sense_field();return 0;}
    BOT.data_pointer=(u32)BOT.data;return 1;
}
FN(native_usb_prevent_allow)
u32 native_usb_prevent_allow(void)
{BOT.device_bytes=0;if(!native_usb_check(SCSI_NO_DATA))native_usb_sense_field();return 0;}
FN(native_usb_unknown_command)
u32 native_usb_unknown_command(void)
{
    BOT.device_bytes=0;if(!(BOT.media_flags&USB_BOT_REPORT_RESET))native_usb_sense_opcode();
    else{BOT.media_flags&=USB_CLEAR_BITS8(USB_BOT_REPORT_RESET);native_usb_sense_reset();}return 0;
}
FN(native_usb_read10)
u32 native_usb_read10(void)
{
    u32 count=cdb_count();BOT.device_bytes=count*BOT.sector_bytes;if(native_usb_check(SCSI_DATA_IN))return 0;
    BOT.lba=cdb_lba();if(BOT.last_lba<BOT.lba+count-1){native_usb_sense_lba();return 0;}
    native_usb_clear_sense();if(BOT.device_bytes){BOT.io_flags|=USB_BOT_USE_DMA;
        if(native_usb_raw_read(native_usb_storage_device,BOT.lba,count,(u32)&USB_DEVICE.dma_window[0]))native_usb_halt3(USB_SCSI_READ_10);}
    return 1;
}
FN(native_usb_write10)
u32 native_usb_write10(void)
{
    u32 count=cdb_count();BOT.device_bytes=count*BOT.sector_bytes;if(native_usb_check(SCSI_DATA_OUT))return 0;
    BOT.lba=cdb_lba();if(BOT.last_lba<BOT.lba+count-1){native_usb_sense_lba();return 0;}
    native_usb_clear_sense();if(BOT.device_bytes){USB_SESSION.write_lba=BOT.lba;USB_SESSION.write_count=count;BOT.io_flags|=USB_BOT_USE_DMA;}return 1;
}
FN(native_usb_seek10)
u32 native_usb_seek10(void)
{
    BOT.device_bytes=0;if(native_usb_check(SCSI_NO_DATA))return 0;BOT.lba=cdb_lba();
    if(BOT.last_lba<BOT.lba){native_usb_sense_lba();return 0;}native_usb_clear_sense();return 1;
}
FN(native_usb_verify10)
u32 native_usb_verify10(void)
{
    BOT.device_bytes=0;if(native_usb_check(SCSI_NO_DATA))return 0;BOT.lba=cdb_lba();
    if(BOT.last_lba<BOT.lba+cdb_count()-1){native_usb_sense_lba();return 0;}
    if(USB_DEVICE.command.cdb[1]&2){native_usb_sense_field();return 0;}native_usb_clear_sense();return 1;
}
FN(native_usb_start_stop)
u32 native_usb_start_stop(void)
{
    BOT.device_bytes=0;if(native_usb_check(SCSI_NO_DATA))return 0;
    if(USB_DEVICE.command.cdb[4]&2){native_usb_sense_field();return 0;}native_usb_clear_sense();return 1;
}
