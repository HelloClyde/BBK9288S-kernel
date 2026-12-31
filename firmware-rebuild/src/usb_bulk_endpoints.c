/* Packet policy, byte streaming, completion and block commit remain C.
 * Volatile port transactions retain stock read/ACK/RMW/write ordering. */
#include "native_usb_endpoint_bits.h"
#include "native_usb_endpoint_event.h"
#include "native_usb_bot_flags.h"
#include "native_usb_states.h"
#include "native_usb_command_result.h"
#include "native_usb_dma_registers.h"
#include "usb_transport_abi.h"
#include "physical_read_cpu.h"

/* DMA branch only. The controller changes each direction bit separately
 * before the pipe reset, then samples the count before issuing GO. The
 * stock firmware uses a single C33 byte bit instruction at each site. */
enum {
    USB_DMA_IN_BIT = 0,
    USB_DMA_OUT_BIT = 1,
    USB_DMA_EP_HOLD_BIT = 1,
    USB_DMA_TAIL_MODE_BIT = 6,
    USB_DMA_GO_BIT = 0
};
_Static_assert((1u<<USB_DMA_IN_BIT)==USB_PIPE_BULK_IN_BIT &&
               (1u<<USB_DMA_OUT_BIT)==USB_PIPE_BULK_OUT_BIT &&
               (1u<<USB_DMA_EP_HOLD_BIT)==USB_EP_HOLD,
               "DMA endpoint bit positions");
/* Stock bulk IN at 02084648 and OUT at 0208495e both reload the
 * low byte with LD.UB after three port writes. The earlier LD.W
 * supplies only the high three bytes. C33 stores the low byte at
 * offset zero. Keep the volatile byte read separate from the word. */
_Static_assert(sizeof(BOT.transfer_bytes)==4 &&
               offsetof(UsbBot,transfer_bytes)==24, "BOT DMA count field");
static void count_to_dma_ports(void)
{
    const u32 count=BOT.transfer_bytes;
    USB_IO(dma_count[0])=(u8)(count>>24);
    USB_IO(dma_count[1])=(u8)(count>>16);
    USB_IO(dma_count[2])=(u8)(count>>8);
    USB_IO(dma_count[3])=*(const volatile u8 *)&BOT.transfer_bytes;
}
static void send_bytes(u32 count)
{
    if((int)count<=0)return;
    do{u32 p=BOT.data_pointer;u8 byte=B8(p);++p;USB_IO(fifo_data)=byte;BOT.data_pointer=p;}while((int)--count>0);
}
FN(native_usb_bulk_in_start)
void native_usb_bulk_in_start(void)
{
    u8 value=USB_IO(irq.data[1]);USB_IO(irq.data[1])=value;value=USB_IO(irq.data[2]);USB_IO(irq.data[2])=value;
    if(BOT.io_flags&USB_BOT_USE_DMA){
        physical_atomic_clear(C33_REG_ADDR(USB_IO(dma_direction)),USB_DMA_OUT_BIT);
        physical_atomic_set(C33_REG_ADDR(USB_IO(dma_direction)),USB_DMA_IN_BIT);
        physical_atomic_set(C33_REG_ADDR(USB_IO(pipe_reset)),USB_DMA_IN_BIT);
        physical_atomic_clear(C33_REG_ADDR(USB_IO(endpoint_control[0])),USB_DMA_EP_HOLD_BIT);
        if(((u32)USB_DEVICE.ep_length[0]-1)&BOT.transfer_bytes)
            physical_atomic_set(C33_REG_ADDR(USB_IO(dma_mode)),USB_DMA_TAIL_MODE_BIT);
        count_to_dma_ports();
        physical_atomic_set(C33_REG_ADDR(USB_IO(dma_control)),USB_DMA_GO_BIT);
        BOT.transfer_bytes=0;
    }else{
        value=USB_IO(irq.data[0]);USB_IO(irq.data[0])=value;USB_IO(mask.data[0]) |= USB_IRQ_IN_COMPLETE;USB_IO(dma_mode)&=0xbf;USB_IO(endpoint_control[0]) |= USB_EP_HOLD;
        if(BOT.transfer_bytes>=USB_DEVICE.ep_length[0]){
            USB_IO(fifo_address_low) |= USB_PIPE_BULK_IN_BIT;USB_IO(fifo_control) |= USB_FIFO_WRITE;send_bytes(USB_DEVICE.ep_length[0]);USB_IO(fifo_control) &= USB_CLEAR_BITS8(USB_FIFO_WRITE);USB_IO(fifo_address_low) &= USB_CLEAR_BITS8(USB_PIPE_BULK_IN_BIT);
            BOT.transfer_bytes-=USB_DEVICE.ep_length[0];
        }else{
            USB_IO(fifo_address_low) |= USB_PIPE_BULK_IN_BIT;USB_IO(fifo_control) |= USB_FIFO_WRITE;send_bytes(BOT.transfer_bytes);USB_IO(fifo_control) &= USB_CLEAR_BITS8(USB_FIFO_WRITE);USB_IO(fifo_address_low) &= USB_CLEAR_BITS8(USB_PIPE_BULK_IN_BIT);
            BOT.transfer_bytes=0;USB_IO(endpoint_control[0]) |= USB_EP_IN_COMMIT;
        }
        USB_IO(endpoint_control[0]) &= USB_CLEAR_BITS8(USB_EP_HOLD);
    }
    USB_DEVICE.ep_in=USB_PIPE_WAIT;USB_DEVICE.event_code.bulk_in=USB_EVENT_NONE;
}
FN(native_usb_bulk_in_wait)
void native_usb_bulk_in_wait(void)
{
    u8 event=USB_DEVICE.event_code.bulk_in;
    if(event==USB_EVENT_BULK_IN_COMPLETE){USB_DEVICE.event_code.bulk_in=USB_EVENT_NONE;USB_DEVICE.retries.bulk_in=0;USB_DEVICE.bot_state=USB_COMMAND_STATUS;USB_DEVICE.ep_in=USB_PIPE_IDLE;BOT.io_flags|=USB_BOT_TRANSFER_COMPLETE;return;}
    if(event==USB_EVENT_IN_COMPLETE){
        USB_DEVICE.event_code.bulk_in=USB_EVENT_NONE;USB_DEVICE.retries.bulk_in=0;USB_IO(mask.data[0]) &= USB_CLEAR_BITS8(USB_IRQ_IN_COMPLETE);
        if(BOT.transfer_bytes){USB_DEVICE.ep_in=USB_PIPE_START;return;}
        USB_DEVICE.bot_state=USB_COMMAND_STATUS;USB_DEVICE.ep_in=USB_PIPE_IDLE;BOT.io_flags|=USB_BOT_TRANSFER_COMPLETE;
        if(!USB_DEVICE.interface_no&&BOT.host_bytes!=BOT.device_bytes){USB_IO(endpoint_control[0]) |= USB_EP_HALT;USB_DEVICE.bot_state=USB_COMMAND_DATA;USB_DEVICE.ep_in=USB_PIPE_HALTED;}return;
    }
    if(event==USB_EVENT_IN_CHECK_HALT){USB_DEVICE.event_code.bulk_in=USB_EVENT_NONE;if(USB_IO(endpoint_control[0]) & USB_EP_HALT)native_usb_halt3(14);return;}
    if(!USB_DEVICE.interface_no){
        if(!(USB_IO(irq.data[1]) & USB_IRQ_OUT_RETRY))return;USB_IO(irq.data[1]) = USB_IRQ_OUT_RETRY;USB_DEVICE.retries.bulk_in=(u8)(USB_DEVICE.retries.bulk_in+1);
        if(USB_DEVICE.retries.bulk_in<=USB_ENDPOINT_RETRY_LIMIT)return;USB_DEVICE.event_code.bulk_in=USB_EVENT_NONE;USB_DEVICE.retries.bulk_in=0;USB_IO(sequence) |= USB_SEQUENCE_RECOVER;USB_DEVICE.bot_state=USB_COMMAND_RECOVERY;USB_DEVICE.ep_in=USB_PIPE_HALTED;USB_DEVICE.ep_out=USB_PIPE_HALTED;
    }else{
        if(!(USB_IO(irq.data[1]) & USB_IRQ_OUT_RETRY)&&!(USB_IO(irq.data[2]) & USB_IRQ_IN_RETRY))return;USB_IO(irq.data[1]) = USB_IRQ_OUT_RETRY;USB_IO(irq.data[2]) = USB_IRQ_IN_RETRY;
        /* Stock legacy-interface IN path tests retry without incrementing it. */
        if(USB_DEVICE.retries.bulk_in<=USB_ENDPOINT_RETRY_LIMIT)return;USB_DEVICE.event_code.bulk_in=USB_EVENT_NONE;USB_DEVICE.retries.bulk_in=0;USB_IO(endpoint_control[0]) |= USB_EP_HALT;USB_IO(endpoint_control[1]) |= USB_EP_HALT;
        USB_DEVICE.bot_state=USB_COMMAND_STATUS;USB_DEVICE.status=USB_RESULT_PHASE_ERROR;USB_DEVICE.ep_in=USB_PIPE_HALTED;USB_DEVICE.ep_out=USB_PIPE_HALTED;USB_DEVICE.cbi=USB_PIPE_START;
    }
}
FN(native_usb_bulk_in)
void native_usb_bulk_in(void)
{switch(USB_DEVICE.ep_in){case USB_PIPE_START:native_usb_bulk_in_start();break;case USB_PIPE_WAIT:native_usb_bulk_in_wait();break;default:native_usb_halt3(13);break;}}
FN(native_usb_bulk_out_start)
void native_usb_bulk_out_start(void)
{
    USB_DEVICE.event_code.bulk_out=USB_EVENT_NONE;u8 value=USB_IO(irq.data[0]);USB_IO(irq.data[0])=value;value=USB_IO(irq.data[2]);USB_IO(irq.data[2])=value;
    if(BOT.io_flags&USB_BOT_USE_DMA){
        physical_atomic_clear(C33_REG_ADDR(USB_IO(dma_direction)),USB_DMA_IN_BIT);
        physical_atomic_set(C33_REG_ADDR(USB_IO(dma_direction)),USB_DMA_OUT_BIT);
        physical_atomic_set(C33_REG_ADDR(USB_IO(pipe_reset)),USB_DMA_OUT_BIT);
        physical_atomic_clear(C33_REG_ADDR(USB_IO(endpoint_control[1])),USB_DMA_EP_HOLD_BIT);
        count_to_dma_ports();
        physical_atomic_set(C33_REG_ADDR(USB_IO(dma_control)),USB_DMA_GO_BIT);
        BOT.transfer_bytes=0;
        USB_DEVICE.ep_out=USB_PIPE_WAIT;
        return;
    }
    USB_IO(fifo_address_high) |= USB_PIPE_BULK_OUT_BIT;value=USB_IO(line_status);(void)value;u32 count=(u32)USB_IO(fifo_count_high)<<8;count|=USB_IO(fifo_count_low);USB_IO(fifo_address_high) &= USB_CLEAR_BITS8(USB_PIPE_BULK_OUT_BIT);
    if(!count){
        if(!BOT.transfer_bytes)goto finished;
        USB_IO(mask.data[1]) |= USB_IRQ_OUT_READY;USB_IO(endpoint_control[1]) &= USB_CLEAR_BITS8(USB_EP_HOLD);USB_DEVICE.ep_out=USB_PIPE_WAIT;return;
    }
    USB_IO(endpoint_control[1]) |= USB_EP_HOLD;
    if(BOT.transfer_bytes<count){
        if(!USB_DEVICE.interface_no){USB_IO(sequence) |= USB_SEQUENCE_RECOVER;USB_DEVICE.bot_state=USB_COMMAND_RECOVERY;}
        else{USB_IO(endpoint_control[0]) |= USB_EP_HALT;USB_IO(endpoint_control[1]) |= USB_EP_HALT;USB_DEVICE.bot_state=USB_COMMAND_STATUS;USB_DEVICE.status=USB_RESULT_PHASE_ERROR;USB_DEVICE.cbi=USB_PIPE_START;}
        USB_IO(mask.data[1]) &= USB_CLEAR_BITS8(USB_IRQ_OUT_READY);USB_DEVICE.ep_in=USB_PIPE_HALTED;USB_DEVICE.ep_out=USB_PIPE_HALTED;return;
    }
    USB_IO(fifo_address_high) |= USB_PIPE_BULK_OUT_BIT;USB_IO(fifo_control) |= USB_FIFO_READ;
    u32 left=count;if((int)left>0)do{
        u32 p=BOT.data_pointer;u8 byte=USB_IO(fifo_data);B8(p)=byte;
        /* Reread after the destination byte store: preserve pointer aliases. */
        BOT.data_pointer=BOT.data_pointer+1;
    }while((int)--left>0);
    USB_IO(fifo_control) &= USB_CLEAR_BITS8(USB_FIFO_READ);USB_IO(fifo_address_high) &= USB_CLEAR_BITS8(USB_PIPE_BULK_OUT_BIT);BOT.transfer_bytes-=count;
    if(BOT.transfer_bytes){USB_IO(mask.data[1]) |= USB_IRQ_OUT_READY;USB_DEVICE.ep_out=USB_PIPE_WAIT;USB_IO(endpoint_control[1]) &= USB_CLEAR_BITS8(USB_EP_HOLD);return;}
finished:
    USB_DEVICE.bot_state=USB_COMMAND_STATUS;BOT.io_flags|=USB_BOT_TRANSFER_COMPLETE;USB_DEVICE.ep_out=USB_PIPE_IDLE;USB_IO(mask.data[1]) &= USB_CLEAR_BITS8(USB_IRQ_OUT_READY);
}
FN(native_usb_commit_write)
void native_usb_commit_write(void)
{
    /* A single byte bit operation on each bank, with a fresh base
     * read before acknowledgment. The other interrupt lanes are live. */
    enum { USB_DMA_IRQ_BIT = 3 };
    u32 base=USB_DEVICE.controller_base;
    physical_atomic_clear(C33_REG_ADDR(USB_IRQ_BYTE(base,enable[1])),USB_DMA_IRQ_BIT);
    base=USB_DEVICE.controller_base;
    physical_atomic_set(C33_REG_ADDR(USB_IRQ_BYTE(base,flags[1])),USB_DMA_IRQ_BIT);
    if(native_usb_raw_write(native_usb_storage_device,USB_SESSION.write_lba,USB_SESSION.write_count,(u32)&USB_DEVICE.dma_window[0]))native_usb_halt3(0x2a);
}
FN(native_usb_bulk_out_wait)
void native_usb_bulk_out_wait(void)
{
    u8 event=USB_DEVICE.event_code.bulk_out;
    if(event==USB_EVENT_BULK_OUT_COMPLETE){USB_DEVICE.event_code.bulk_out=USB_EVENT_NONE;USB_DEVICE.retries.bulk_out=0;USB_DEVICE.bot_state=USB_COMMAND_STATUS;USB_DEVICE.ep_out=USB_PIPE_IDLE;BOT.io_flags|=USB_BOT_TRANSFER_COMPLETE;native_usb_commit_write();return;}
    if(event==USB_EVENT_OUT_READY){USB_DEVICE.event_code.bulk_out=USB_EVENT_NONE;USB_DEVICE.retries.bulk_out=0;USB_DEVICE.ep_out=USB_PIPE_START;return;}
    if(event==USB_EVENT_OUT_CHECK_HALT){USB_DEVICE.event_code.bulk_out=USB_EVENT_NONE;if(USB_IO(endpoint_control[1]) & USB_EP_HALT)native_usb_halt3(12);return;}
    if(!USB_DEVICE.interface_no){
        if(!(USB_IO(irq.data[0]) & USB_IRQ_IN_RETRY))return;u8 busy=USB_IO(dma_control);if(busy&0x80)return;
        USB_IO(irq.data[0]) = USB_IRQ_IN_RETRY;USB_DEVICE.retries.bulk_out=(u8)(USB_DEVICE.retries.bulk_out+1);if(USB_DEVICE.retries.bulk_out<=USB_ENDPOINT_RETRY_LIMIT)return;
        USB_DEVICE.event_code.bulk_out=USB_EVENT_NONE;USB_DEVICE.retries.bulk_out=0;USB_IO(sequence) |= USB_SEQUENCE_RECOVER;USB_DEVICE.bot_state=USB_COMMAND_RECOVERY;USB_DEVICE.ep_in=USB_PIPE_HALTED;USB_DEVICE.ep_out=USB_PIPE_HALTED;
    }else{
        if(!(USB_IO(irq.data[0]) & USB_IRQ_IN_RETRY)||!(USB_IO(irq.data[2]) & USB_IRQ_IN_RETRY))return;USB_IO(irq.data[0]) = USB_IRQ_IN_RETRY;USB_IO(irq.data[2]) = USB_IRQ_IN_RETRY;USB_DEVICE.retries.bulk_out=(u8)(USB_DEVICE.retries.bulk_out+1);
        if(USB_DEVICE.retries.bulk_out<=USB_ENDPOINT_RETRY_LIMIT)return;USB_DEVICE.event_code.bulk_out=USB_EVENT_NONE;USB_DEVICE.retries.bulk_out=0;USB_IO(sequence) |= USB_SEQUENCE_RECOVER;USB_IO(endpoint_control[0]) |= USB_EP_HALT;USB_IO(endpoint_control[1]) |= USB_EP_HALT;
        USB_DEVICE.bot_state=USB_COMMAND_STATUS;USB_DEVICE.status=USB_RESULT_PHASE_ERROR;USB_DEVICE.ep_in=USB_PIPE_HALTED;USB_DEVICE.ep_out=USB_PIPE_HALTED;USB_DEVICE.cbi=USB_PIPE_START;
    }
}
FN(native_usb_bulk_out)
void native_usb_bulk_out(void)
{switch(USB_DEVICE.ep_out){case USB_PIPE_START:native_usb_bulk_out_start();break;case USB_PIPE_WAIT:native_usb_bulk_out_wait();break;default:native_usb_halt3(11);break;}}
