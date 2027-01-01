#include "native_usb_endpoint_bits.h"
#include "native_usb_bot_flags.h"
#include "native_usb_setup.h"
#include "native_usb_command_result.h"
#include "native_usb_status_io.h"
#include "usb_transport_abi.h"
FN(native_usb_bot_init)
void native_usb_bot_init(void)
{
    BOT.io_flags&=USB_CLEAR_BITS8(USB_BOT_TRANSFER_COMPLETE | USB_BOT_DATA_IN | USB_BOT_USE_DMA);
    USB_DEVICE.command_flags&=USB_CLEAR_BITS8(USB_COMMAND_READY | USB_COMMAND_WAITING_FOR_CBW);
    BOT.sector_bytes=512;BOT.lba=0;BOT.page_bytes=0;
    BOT.data_pointer=0;BOT.page_pointer=0;BOT.mask_pointer=0;BOT.host_bytes=0;BOT.device_bytes=0;BOT.transfer_bytes=0;BOT.ready_count=0;
    for(unsigned i=0;i<USB_CBI_COMMAND_BYTES;++i)USB_DEVICE.command.cdb[i]=0;
    for(unsigned i=0;i<sizeof(BOT.data);++i)BOT.data[i]=0;
    USB_DEVICE.csw_fields.signature[0]=0x55;USB_DEVICE.csw_fields.signature[1]=0x53;USB_DEVICE.csw_fields.signature[2]=0x42;USB_DEVICE.csw_fields.signature[3]=0x53;
    USB_DEVICE.command.sense.key=0;USB_DEVICE.command.sense.asc=0;USB_DEVICE.command.sense.ascq=0;BOT.media_flags|=USB_BOT_REPORT_RESET;
}
FN(native_usb_prepare_csw)
void native_usb_prepare_csw(void)
{
    USB_DEVICE.csw_fields.tag[0]=USB_DEVICE.cbw_fields.tag[0];USB_DEVICE.csw_fields.tag[1]=USB_DEVICE.cbw_fields.tag[1];USB_DEVICE.csw_fields.tag[2]=USB_DEVICE.cbw_fields.tag[2];USB_DEVICE.csw_fields.tag[3]=USB_DEVICE.cbw_fields.tag[3];
    /* Phase faults suppress subtraction even when lengths differ. */
    u32 residue=0;
    if(USB_DEVICE.status!=USB_RESULT_PHASE_ERROR)
        residue=BOT.host_bytes-BOT.device_bytes;
    USB_DEVICE.csw_fields.residue[0]=residue;USB_DEVICE.csw_fields.residue[1]=residue>>8;USB_DEVICE.csw_fields.residue[2]=residue>>16;USB_DEVICE.csw_fields.residue[3]=residue>>24;
    USB_DEVICE.csw_fields.status=USB_DEVICE.status;BOT.io_flags&=USB_CLEAR_BITS8(USB_BOT_USE_DMA);BOT.transfer_bytes=USB_CSW_LENGTH;BOT.device_bytes=BOT.host_bytes;
    BOT.data_pointer=(u32)&USB_DEVICE.csw[0];USB_DEVICE.ep_in=USB_PIPE_START;
}
FN(native_usb_setup_dma)
void native_usb_setup_dma(void)
{
    u32 p=USB_DEVICE.controller_base;USB_DMA_BYTE(p,control)&=0xfe;
    p=USB_DEVICE.controller_base;USB_IRQ_BYTE(p,route[9])=(USB_IRQ_BYTE(p,route[9])&15)|16;
    p=USB_DEVICE.controller_base;USB_DMA_BYTE(p,mode)|=1;
    p=USB_DEVICE.controller_base;USB_DMA_BYTE(p,count.lane[3])|=0x80;
    p=USB_DEVICE.controller_base;USB_DMA_BYTE(p,destination.lane[3])&=0x3f;
    if(BOT.io_flags&USB_BOT_DATA_IN){
        p=USB_DEVICE.controller_base;u32 address=BOT.dma_buffer&USB_DMA_ADDRESS_BITS;
        USB_DMA_WORD(p,source.word)=(USB_DMA_WORD(p,source.word)&~USB_DMA_ADDRESS_BITS)|address;
        USB_DMA_WORD(p,destination.word)=(USB_DMA_WORD(p,destination.word)&~USB_DMA_ADDRESS_BITS)|USB_DMA_PERIPHERAL;
        USB_DMA_BYTE(p,source.lane[3])|=USB_DMA_MEMORY_MODE;
        p=USB_DEVICE.controller_base;USB_DMA_BYTE(p,destination.lane[3])&=USB_CLEAR_BITS8(USB_DMA_MEMORY_MODE);
    }else{
        p=USB_DEVICE.controller_base;USB_DMA_WORD(p,source.word)=(USB_DMA_WORD(p,source.word)&~USB_DMA_ADDRESS_BITS)|USB_DMA_PERIPHERAL;
        u32 address=BOT.dma_buffer&USB_DMA_ADDRESS_BITS;
        USB_DMA_WORD(p,destination.word)=(USB_DMA_WORD(p,destination.word)&~USB_DMA_ADDRESS_BITS)|address;
        USB_DMA_BYTE(p,source.lane[3])&=USB_CLEAR_BITS8(USB_DMA_MEMORY_MODE);
        p=USB_DEVICE.controller_base;USB_DMA_BYTE(p,destination.lane[3])|=USB_DMA_MEMORY_MODE;
    }
    p=USB_DEVICE.controller_base;USB_DMA_BYTE(p,source.lane[3])&=0xbf;
    p=USB_DEVICE.controller_base;u32 count=BOT.transfer_bytes&USB_DMA_COUNT_BITS;
    USB_DMA_WORD(p,count.word)=(USB_DMA_WORD(p,count.word)&~USB_DMA_COUNT_BITS)|count;USB_IRQ_BYTE(p,priority[4])|=0x70;
    p=USB_DEVICE.controller_base;USB_IRQ_BYTE(p,flags[1])|=8;
    p=USB_DEVICE.controller_base;USB_IRQ_BYTE(p,enable[1])&=0xf7;
    p=USB_DEVICE.controller_base;USB_DMA_BYTE(p,control)|=1;
}
FN(native_usb_stop_dma)
void native_usb_stop_dma(void){u32 p=USB_DEVICE.controller_base;USB_DMA_BYTE(p,control)&=0xfe;}
FN(native_usb_bot_wait_cbw)
void native_usb_bot_wait_cbw(void)
{
    u8 command=USB_DEVICE.command_flags;
    if(command&USB_COMMAND_READY){
        USB_DEVICE.command_flags=command&USB_CLEAR_BITS8(USB_COMMAND_READY);
        native_usb_trace_noop(4);
        USB_DEVICE.bulk_phase=USB_BULK_DISPATCH;
        return;
    }
    /* CBI receives commands on EP0. Re-read the volatile latch for BOT. */
    if(USB_DEVICE.interface_no)return;
    command=USB_DEVICE.command_flags;
    if(command&USB_COMMAND_WAITING_FOR_CBW){
        u8 flags=BOT.io_flags;
        if(!(flags&USB_BOT_TRANSFER_COMPLETE))return;
        USB_DEVICE.command_flags=command&USB_CLEAR_BITS8(USB_COMMAND_WAITING_FOR_CBW);
        BOT.io_flags=flags&USB_CLEAR_BITS8(USB_BOT_TRANSFER_COMPLETE);
        native_usb_decode_cbw();
    }else{
        USB_DEVICE.command_flags|=USB_COMMAND_WAITING_FOR_CBW;
        BOT.io_flags&=USB_CLEAR_BITS8(USB_BOT_USE_DMA);
        BOT.transfer_bytes=USB_CBW_LENGTH;
        BOT.data_pointer=(u32)&USB_DEVICE.cbw[0];
        USB_DEVICE.ep_out=USB_PIPE_START;
    }
}
FN(native_usb_bot_dispatch)
void native_usb_bot_dispatch(void)
{
    if(USB_DEVICE.command.cdb[0]!=USB_SCSI_TEST_UNIT_READY)BOT.ready_count=0;
    u32 result;
    switch(USB_DEVICE.command.cdb[0]){
    case USB_SCSI_TEST_UNIT_READY:result=native_usb_test_ready();break;
    case USB_SCSI_REQUEST_SENSE:result=native_usb_request_sense();break;
    case USB_SCSI_INQUIRY:result=native_usb_inquiry();break;
    case USB_SCSI_START_STOP_UNIT:result=native_usb_start_stop();break;
    case USB_SCSI_SEND_DIAGNOSTIC:result=native_usb_send_diagnostic();break;
    case USB_SCSI_PREVENT_ALLOW_REMOVAL:result=native_usb_prevent_allow();break;
    case USB_SCSI_READ_FORMAT_CAPACITY:result=native_usb_read_format_capacities();break;
    case USB_SCSI_READ_CAPACITY_10:native_boot_ram_storage.read_capacity=1;result=native_usb_read_capacity();break;
    case USB_SCSI_READ_10:result=native_usb_read10();break;
    case USB_SCSI_WRITE_10:result=native_usb_write10();break;
    case USB_SCSI_SEEK_10:result=native_usb_seek10();break;
    case USB_SCSI_VERIFY_10:result=native_usb_verify10();break;
    case USB_SCSI_MODE_SELECT_10:result=native_usb_mode_select();break;
    case USB_SCSI_MODE_SENSE_10:result=native_usb_mode_sense();break;
    default:result=native_usb_unknown_command();break;
    }
    if(result==1){
        if(!BOT.device_bytes)goto finished;
        USB_DEVICE.bot_state=USB_COMMAND_DATA;BOT.transfer_bytes=BOT.device_bytes;
        if(BOT.io_flags&USB_BOT_USE_DMA)native_usb_setup_dma();
        if(BOT.io_flags&USB_BOT_DATA_IN)USB_DEVICE.ep_in=USB_PIPE_START;else USB_DEVICE.ep_out=USB_PIPE_START;
    }else{
        if(!BOT.host_bytes)goto finished;
        BOT.device_bytes=0;USB_DEVICE.bot_state=USB_COMMAND_DATA;
        if(BOT.io_flags&USB_BOT_DATA_IN){USB_IO(endpoint_control[0]) |= USB_EP_HALT;USB_DEVICE.ep_in=USB_PIPE_HALTED;}
        else{
            USB_IO(endpoint_control[1]) |= USB_EP_HOLD;native_usb_tick_reset();while(native_usb_tick_expired(1)!=1){}native_usb_tick_finish();
            USB_IO(fifo_address_high) |= USB_PIPE_BULK_OUT_BIT;u32 count=(u32)USB_IO(fifo_count_high)<<8;count|=USB_IO(fifo_count_low);USB_IO(fifo_address_high) &= USB_CLEAR_BITS8(USB_PIPE_BULK_OUT_BIT);
            if(BOT.host_bytes<=count){USB_IO(pipe_reset) |= USB_PIPE_BULK_OUT_BIT;goto finished;}
            USB_IO(endpoint_control[1]) |= USB_EP_HALT;USB_DEVICE.ep_out=USB_PIPE_HALTED;
        }
    }
    USB_DEVICE.bulk_phase=USB_BULK_WAIT_DATA;return;
finished:
    USB_DEVICE.bot_state=USB_COMMAND_STATUS;BOT.io_flags|=USB_BOT_TRANSFER_COMPLETE;USB_DEVICE.bulk_phase=USB_BULK_WAIT_DATA;
}
FN(native_usb_bot_wait_data)
void native_usb_bot_wait_data(void)
{
    u8 flags=BOT.io_flags;if(!(flags&USB_BOT_TRANSFER_COMPLETE)||USB_DEVICE.bot_state!=USB_COMMAND_STATUS)return;BOT.io_flags=flags&USB_CLEAR_BITS8(USB_BOT_TRANSFER_COMPLETE);USB_IO(endpoint_control[1]) |= USB_EP_HOLD;
    if(USB_DEVICE.command.cdb[0]==USB_SCSI_MODE_SELECT_10)native_usb_commit_mode_select();
    if(!USB_DEVICE.interface_no){native_usb_prepare_csw();USB_DEVICE.bulk_phase=USB_BULK_WAIT_CSW;native_usb_trace_noop(5);}
    else{USB_DEVICE.cbi=USB_PIPE_START;USB_DEVICE.bulk_phase=USB_BULK_WAIT_CBW;}
}
FN(native_usb_bot_wait_csw)
void native_usb_bot_wait_csw(void)
{
    u8 flags=BOT.io_flags;
    if(flags&USB_BOT_TRANSFER_COMPLETE){
        BOT.io_flags=flags&USB_CLEAR_BITS8(USB_BOT_TRANSFER_COMPLETE);
        USB_DEVICE.bulk_phase=USB_BULK_WAIT_CBW;
        native_usb_trace_noop(5);
    }
}
FN(native_usb_bot_step)
void native_usb_bot_step(void)
{
    if(USB_DEVICE.configuration!=USB_CONFIGURED_STATE)return;
    switch(USB_DEVICE.bulk_phase){
    case USB_BULK_WAIT_CBW:native_usb_bot_wait_cbw();break;case USB_BULK_DISPATCH:native_usb_bot_dispatch();break;
    case USB_BULK_WAIT_DATA:native_usb_bot_wait_data();break;case USB_BULK_WAIT_CSW:native_usb_bot_wait_csw();break;
    default:native_usb_halt3(5);break;
    }
}
