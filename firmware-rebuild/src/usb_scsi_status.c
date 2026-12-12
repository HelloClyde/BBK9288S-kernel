#include "usb_transport_abi.h"
static void sense(u8 key,u8 asc){D8(0x1c8)=key;D8(0x1c9)=asc;D8(0x1ca)=0;D8(0x4c)=1;}
#define SENSE(n,k,a) FN(n) void n(void){sense(k,a);}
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
void native_usb_clear_sense(void){D8(0x1c8)=0;D8(0x1c9)=0;D8(0x1ca)=0;D8(0x4c)=0;}
FN(native_usb_check)
u32 native_usb_check(u32 direction)
{
    if(D8(0x69)==1){
        if(direction!=255)BOT.io_flags=(BOT.io_flags&0xbf)|((direction&1)<<6);
        BOT.host_bytes=BOT.device_bytes;
    }else{
        if(BOT.host_bytes!=BOT.device_bytes){D8(0x4c)=2;return 1;}
        if(BOT.host_bytes && ((BOT.io_flags>>6)&1)!=direction){D8(0x4c)=2;return 1;}
    }
    if(D8(0x1bc)!=3 && D8(0x1bc)!=0x12){
        u8 flags=BOT.media_flags;if(flags&1){BOT.media_flags=flags&0xfe;native_usb_sense_reset();return 1;}
    }
    if(D8(0x1bd)&0xe0){native_usb_sense_lun();return 1;}
    return 0;
}
FN(native_usb_tick_reset)
void native_usb_tick_reset(void){D8(0x3d)=0;}
FN(native_usb_tick_finish)
void native_usb_tick_finish(void){}
FN(native_usb_tick_expired)
u32 native_usb_tick_expired(u32 limit){return D8(0x3d)>=(u8)limit;}
FN(native_usb_trace_noop)
void native_usb_trace_noop(u32 value){(void)value;}
FN(native_usb_raw_read)
u32 native_usb_raw_read(u32 device,u32 sector,u32 count,u32 buffer)
{native_usb_storage_busy=1;native_usb_backend_block_read(device,sector,count,buffer);native_usb_storage_busy=0;return 0;}
FN(native_usb_raw_write)
u32 native_usb_raw_write(u32 device,u32 sector,u32 count,u32 buffer)
{
    if(sector<=255){
        do{--count;++sector;if(!count)return 0;buffer+=512;}while(sector<=255);
    }
    native_usb_storage_busy=1;native_usb_backend_block_write(device,sector,count,buffer);native_usb_storage_busy=0;return 0;
}
