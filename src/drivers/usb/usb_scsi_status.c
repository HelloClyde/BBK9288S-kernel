#include "native_usb_bot_flags.h"
#include "native_usb_scsi_records.h"
#include "native_usb_command_result.h"
#define SENSE(n,k,a) FN(n) void n(void) { usb_publish_sense(k,a,0,USB_RESULT_FAILED); }
SENSE(native_usb_sense_length,5,0x1a)
SENSE(native_usb_sense_opcode,5,0x20)
SENSE(native_usb_sense_lba,5,0x21)
SENSE(native_usb_sense_field,5,0x24)
SENSE(native_usb_sense_lun,5,0x25)
SENSE(native_usb_sense_parameter,5,0x26)
SENSE(native_usb_sense_saving,5,0x39)
SENSE(native_usb_sense_changed,6,0x28)
SENSE(native_usb_sense_reset,6,0x29)
FN(native_usb_clear_sense)
void native_usb_clear_sense(void)
{
    usb_publish_sense(0,0,0,USB_RESULT_PASSED);
}
FN(native_usb_check)
u32 native_usb_check(u32 direction)
{
    if(USB_DEVICE.interface_no==1){
        if(direction!=SCSI_NO_DATA)BOT.io_flags=(BOT.io_flags&USB_CLEAR_BITS8(USB_BOT_DATA_IN))|((direction&1)<<USB_BOT_DIRECTION_SHIFT);
        BOT.host_bytes=BOT.device_bytes;
    }else{
        if(BOT.host_bytes!=BOT.device_bytes){USB_DEVICE.status=USB_RESULT_PHASE_ERROR;return 1;}
        if(BOT.host_bytes && ((BOT.io_flags>>USB_BOT_DIRECTION_SHIFT)&1)!=direction){USB_DEVICE.status=USB_RESULT_PHASE_ERROR;return 1;}
    }
    if(USB_DEVICE.command.cdb[0]!=USB_SCSI_REQUEST_SENSE && USB_DEVICE.command.cdb[0]!=USB_SCSI_INQUIRY){
        u8 flags=BOT.media_flags;if(flags&USB_BOT_REPORT_RESET){BOT.media_flags=flags&USB_CLEAR_BITS8(USB_BOT_REPORT_RESET);native_usb_sense_reset();return 1;}
    }
    if(USB_DEVICE.command.cdb[1]&0xe0){native_usb_sense_lun();return 1;}
    return 0;
}
FN(native_usb_tick_reset)
void native_usb_tick_reset(void){USB_DEVICE.ticks=0;}
FN(native_usb_tick_finish)
void native_usb_tick_finish(void){}
FN(native_usb_tick_expired)
u32 native_usb_tick_expired(u32 limit){return USB_DEVICE.ticks>=(u8)limit;}
FN(native_usb_trace_noop)
void native_usb_trace_noop(u32 value){(void)value;}
FN(native_usb_raw_read)
u32 native_usb_raw_read(u32 device,u32 sector,u32 count,u32 buffer)
{native_usb_storage_busy=1;native_usb_BlockReadCAdapter(device,sector,count,buffer);native_usb_storage_busy=0;return 0;}
FN(native_usb_raw_write)
u32 native_usb_raw_write(u32 device,u32 sector,u32 count,u32 buffer)
{
    /* This USB path advances the input on skipped sectors. The lower
     * filesystem path advances only the LBA and leaves the input in place. */
    if(sector<FS_PREFIX_SECTORS){
        do{--count;++sector;if(!count)return 0;buffer+=FS_SECTOR_BYTES;}while(sector<FS_PREFIX_SECTORS);
    }
    native_usb_storage_busy=1;native_usb_BlockWriteCAdapter(device,sector,count,buffer);native_usb_storage_busy=0;return 0;
}
