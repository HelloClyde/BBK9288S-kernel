/* Pinned original BOT/SCSI state. Endpoint/FIFO and IRQ front end are separate. */
#ifndef PRIVATE_USB_TRANSPORT_ABI_H
#define PRIVATE_USB_TRANSPORT_ABI_H
#include "native_subsystems.h"
typedef unsigned u32;typedef unsigned char u8;typedef unsigned short u16;
#define FN(n) __attribute__((section(".c_" #n)))
typedef struct {
    u32 dma_buffer,last_lba,sector_bytes,data_pointer,host_bytes,device_bytes,transfer_bytes;
    u8 media_flags,pad1[3],io_flags,pad2[3];
    u8 data[2048];
    u32 lba,page_pointer,mask_pointer;
    u8 page_bytes,ready_count,pad3[2];
} UsbBot;
_Static_assert(offsetof(UsbBot,data)==36 && offsetof(UsbBot,lba)==0x824,"BOT buffer/tail ABI");
_Static_assert(offsetof(UsbBot,io_flags)==32 && offsetof(UsbBot,ready_count)==0x831,"BOT flags ABI");
extern volatile UsbBot native_usb_bot;
extern volatile u8 native_usb_device_ram[],native_usb_storage_state[];
extern volatile u32 native_usb_storage_busy,native_usb_storage_device;
extern const u8 native_usb_inquiry_data[],native_usb_mode_pages[];
#define D8(o) (native_usb_device_ram[(o)])
#define D16(o) (*(volatile u16*)&native_usb_device_ram[(o)])
#define D32(o) (*(volatile u32*)&native_usb_device_ram[(o)])
#define S32(o) (*(volatile u32*)&native_usb_storage_state[(o)])
#define B8(a) (*(volatile u8*)(u32)(a))
#define B32(a) (*(volatile u32*)(u32)(a))
#define P8(o) B8(0x01000000u+(o))
#define BOT native_usb_bot
typedef u32(*UsbProc)(void);
void native_usb_tick_reset(void),native_usb_tick_finish(void),native_usb_trace_noop(u32);
u32 native_usb_tick_expired(u32);
void native_usb_cpu_enable(void),native_usb_cpu_disable(void),native_usb_backend_diagnostic(u32);
u32 native_usb_backend_block_read(u32,u32,u32,u32),native_usb_backend_block_write(u32,u32,u32,u32);
u32 native_usb_raw_read(u32,u32,u32,u32),native_usb_raw_write(u32,u32,u32,u32);
u32 native_usb_decode_cbw(void),native_usb_get_max_lun(void);
void native_usb_bot_init(void),native_usb_prepare_csw(void),native_usb_setup_dma(void),native_usb_stop_dma(void);
void native_usb_bot_step(void),native_usb_bot_wait_cbw(void),native_usb_bot_dispatch(void),native_usb_bot_wait_data(void),native_usb_bot_wait_csw(void);
void native_usb_bulk_in(void),native_usb_bulk_in_start(void),native_usb_bulk_in_wait(void);
void native_usb_bulk_out(void),native_usb_bulk_out_start(void),native_usb_bulk_out_wait(void),native_usb_commit_write(void);
u32 native_usb_class_request(void),native_usb_bot_reset_request(void),native_usb_adsc_request(void),native_usb_check(u32);
void native_usb_clear_sense(void);
void native_usb_sense_length(void),native_usb_sense_opcode(void),native_usb_sense_lba(void),native_usb_sense_field(void),native_usb_sense_lun(void);
void native_usb_sense_parameter(void),native_usb_sense_saving(void),native_usb_sense_changed(void),native_usb_sense_reset(void);
u32 native_usb_test_ready(void),native_usb_request_sense(void),native_usb_inquiry(void),native_usb_read_capacity(void),native_usb_read_format_capacities(void);
u32 native_usb_mode_select(void),native_usb_commit_mode_select(void),native_usb_mode_sense(void),native_usb_compare_mode_page(void);
void native_usb_find_mode_page(u32);
u32 native_usb_prevent_allow(void),native_usb_send_diagnostic(void),native_usb_unknown_command(void),native_usb_read10(void),native_usb_seek10(void);
u32 native_usb_start_stop(void),native_usb_verify10(void),native_usb_write10(void);
static inline void reset_bulk_pipes(void)
{
    native_usb_trace_noop(5);
    if(P8(0x92)&0x80){
        native_usb_stop_dma();native_usb_cpu_enable();P8(0x92)|=2;
        while(P8(0x92)&0x80){}
        P8(0x26)|=1;P8(0x26)|=2;P8(3)=1;native_usb_cpu_disable();
    }else{P8(0x26)|=1;P8(0x26)|=2;}
    P8(0x41)|=2;D8(0x32)=2;D8(0x33)=2;D8(0x36)=0;
}
static inline u32 cdb_lba(void)
{u32 a=D8(0x1be);a=(a<<8)+D8(0x1bf);a=(a<<8)+D8(0x1c0);return(a<<8)+D8(0x1c1);}
static inline u32 cdb_count(void){return((u32)D8(0x1c3)<<8)|D8(0x1c4);}
#endif
