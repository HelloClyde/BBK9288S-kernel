/* Pinned original BOT/SCSI state. Endpoint/FIFO and IRQ front end are separate. */
#ifndef PRIVATE_USB_TRANSPORT_ABI_H
#define PRIVATE_USB_TRANSPORT_ABI_H
#include "usb_ram.h"
#include "native_fs_block_calls.h"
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
#include "native_usb_message.h"
extern volatile u32 native_usb_storage_busy;
extern const u8 native_usb_inquiry_data[],native_usb_mode_pages[];
#define B8(a) (*(volatile u8*)(u32)(a))
#define B32(a) (*(volatile u32*)(u32)(a))
#include "native_usb_ports.h"
#define BOT native_usb_bot
typedef u32(*UsbProc)(void);
void native_usb_tick_reset(void),native_usb_tick_finish(void),native_usb_trace_noop(u32);
u32 native_usb_tick_expired(u32);
void native_usb_ie_clear(void),native_usb_ie_set(void),native_usb_halt3(u32);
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
    if(USB_IO(dma_control)&0x80){ /* Mask interrupts until the DMA and transfer flags are reset. */
        native_usb_stop_dma();native_usb_ie_clear();USB_IO(dma_control)|=2;
        while(USB_IO(dma_control)&0x80){}
        USB_IO(pipe_reset)|=1;USB_IO(pipe_reset)|=2;USB_IO(irq.transfer)=1;native_usb_ie_set();
    }else{USB_IO(pipe_reset)|=1;USB_IO(pipe_reset)|=2;}
    USB_IO(endpoint_control[1])|=2;USB_DEVICE.ep_in=2;USB_DEVICE.ep_out=2;USB_DEVICE.bot_state=0;
}
static inline u32 cdb_lba(void)
{u32 a=USB_DEVICE.command.cdb[2];a=(a<<8)+USB_DEVICE.command.cdb[3];a=(a<<8)+USB_DEVICE.command.cdb[4];return(a<<8)+USB_DEVICE.command.cdb[5];}
static inline u32 cdb_count(void){return((u32)USB_DEVICE.command.cdb[7]<<8)|USB_DEVICE.command.cdb[8];}
#endif
