/* BBK 9288S. Media initialization, EP0 and bulk transport use this same region.
 * The DMA window describes the address gap up to the BOT state. The size of
 * that window does not set or validate a transfer limit. */
#ifndef BBK_NATIVE_USB_RAM_H
#define BBK_NATIVE_USB_RAM_H
#include "native_subsystems.h"

/* Interrupt samples are collected into the low lane every four bytes.
 * Preserve the original endpoint order, including direction. */
typedef struct {
    native_u8 summary, pad0[3], device, pad1[3], endpoint, pad2[3];
    native_u8 transfer, pad3[3], bus, pad4[3], ep0, pad5[3];
    native_u8 data_in, pad6[3], data_out, pad7[3], interrupt_in;
} UsbLatchedInterrupts;
typedef struct {
    native_u8 control, bulk_in, bulk_out, interrupt_in;
} UsbEndpointStateBytes;
typedef struct {
    native_u8 signature[4], tag[4], length[4], flags, lun, command_length, command[16], pad;
} UsbCommandBlockBytes;
typedef struct {
    native_u8 signature[4], tag[4], residue[4], status, pad[3];
} UsbCommandStatusBytes;
typedef struct {
    native_u32 media_capacity, media_table, active, controller_base;
    union { native_u8 irq_latches[0x21]; UsbLatchedInterrupts irq; };
    native_u8 ep0;
    union {
        struct { native_u8 ep_in, ep_out, cbi; };
        native_u8 data_state[3];
    };
    native_u8 bulk_phase, bot_state, reserved37;
    native_u8 command_flags, reserved39[3], events, ticks, reg3e, reserved3f;
    native_u32 transfer40, transfer44, transfer48;
    native_u8 status, reserved4d[3];
    native_u32 attached;
    native_u8 configuration, reserved55;
    native_u16 device_index, config_index, reserved5a, string_indices[4];
    native_u8 endpoint_address[4], flags, interface_no, reserved6a[2];
    native_u32 control_pointer;
    native_u16 control_offset, control_remaining, control_count;
    UsbEndpointStateBytes retries;
    native_u8 reserved7a[2], control_reply[256];
    UsbEndpointStateBytes event_code;
    native_u8 state180, max_packet;
    native_u16 ep_length[3];
    native_u8 alternate, reserved189[3];
    union { native_u8 cbw[32]; UsbCommandBlockBytes cbw_fields; };
    union { native_u8 csw[16]; UsbCommandStatusBytes csw_fields; };
    /* The last four command bytes share space with the sense fields. */
    union {
        native_u8 cdb[16];
        struct {
            native_u8 command[12], key, asc, ascq, reserved;
        } sense;
    } command;
    native_u8 dma_window[0x10000];
} UsbDeviceFields;

typedef union {
    UsbDeviceFields fields;
    native_u8 bytes[0x101cc];
    native_u16 halfwords[0x101cc/2];
    native_u32 words[0x101cc/4];
} UsbDeviceMemory;
extern volatile UsbDeviceMemory native_usb_device_ram;
extern volatile native_u32 native_usb_storage_device, native_usb_media_sector_size;
extern volatile native_u32 native_usb_register_errors, native_usb_fifo_errors;
#define USB_DEVICE (native_usb_device_ram.fields)
/* Each counter and media word has an independent storage owner.
 * Media capacity and the table pointer are the first two device fields.
 * No array accesses may cross from one NOLOAD object into another. */
_Static_assert(sizeof(native_usb_storage_device)==4 &&
               sizeof(native_usb_media_sector_size)==4,"USB media words");
_Static_assert(sizeof(native_usb_register_errors)==4 &&
               sizeof(native_usb_fifo_errors)==4,"USB diagnostic counters");
_Static_assert(sizeof(UsbDeviceFields)==0x101cc, "USB control, command and DMA extent");
#define USB_POSITION(member,offset) _Static_assert(offsetof(UsbDeviceFields,member)==(offset), "USB " #member)
USB_POSITION(media_capacity,0);
USB_POSITION(media_table,4);
USB_POSITION(active,8);
USB_POSITION(controller_base,12);
USB_POSITION(ep0,0x31);
USB_POSITION(ep_in,0x32);
USB_POSITION(ep_out,0x33);
USB_POSITION(cbi,0x34);
USB_POSITION(bulk_phase,0x35);
USB_POSITION(bot_state,0x36);
USB_POSITION(command_flags,0x38);
USB_POSITION(events,0x3c);
USB_POSITION(transfer40,0x40);
USB_POSITION(status,0x4c);
USB_POSITION(attached,0x50);
USB_POSITION(configuration,0x54);
USB_POSITION(device_index,0x56);
USB_POSITION(config_index,0x58);
USB_POSITION(string_indices,0x5c);
USB_POSITION(endpoint_address,0x64);
USB_POSITION(flags,0x68);
USB_POSITION(interface_no,0x69);
USB_POSITION(control_pointer,0x6c);
USB_POSITION(control_offset,0x70);
USB_POSITION(control_remaining,0x72);
USB_POSITION(control_count,0x74);
USB_POSITION(control_reply,0x7c);
USB_POSITION(max_packet,0x181);
USB_POSITION(ep_length,0x182);
USB_POSITION(alternate,0x188);
USB_POSITION(cbw,0x18c);
USB_POSITION(csw,0x1ac);
USB_POSITION(command.cdb,0x1bc);
USB_POSITION(command.sense.key,0x1c8);
USB_POSITION(dma_window,0x1cc);
USB_POSITION(irq.summary,0x10);
USB_POSITION(irq.device,0x14);
USB_POSITION(irq.endpoint,0x18);
USB_POSITION(irq.transfer,0x1c);
USB_POSITION(irq.bus,0x20);
USB_POSITION(irq.ep0,0x24);
USB_POSITION(irq.data_in,0x28);
USB_POSITION(irq.data_out,0x2c);
USB_POSITION(irq.interrupt_in,0x30);
USB_POSITION(ticks,0x3d);
USB_POSITION(reg3e,0x3e);
USB_POSITION(endpoint_address[0],0x64);
USB_POSITION(endpoint_address[1],0x65);
USB_POSITION(endpoint_address[2],0x66);
USB_POSITION(retries.control,0x76);
USB_POSITION(retries.bulk_in,0x77);
USB_POSITION(retries.bulk_out,0x78);
USB_POSITION(retries.interrupt_in,0x79);
USB_POSITION(control_reply[0],0x7c);
USB_POSITION(control_reply[1],0x7d);
USB_POSITION(event_code.control,0x17c);
USB_POSITION(event_code.bulk_in,0x17d);
USB_POSITION(event_code.bulk_out,0x17e);
USB_POSITION(event_code.interrupt_in,0x17f);
USB_POSITION(state180,0x180);
USB_POSITION(cbw_fields.tag[0],0x190);
USB_POSITION(cbw_fields.tag[1],0x191);
USB_POSITION(cbw_fields.tag[2],0x192);
USB_POSITION(cbw_fields.tag[3],0x193);
USB_POSITION(csw_fields.signature[0],0x1ac);
USB_POSITION(csw_fields.signature[1],0x1ad);
USB_POSITION(csw_fields.signature[2],0x1ae);
USB_POSITION(csw_fields.signature[3],0x1af);
USB_POSITION(csw_fields.tag[0],0x1b0);
USB_POSITION(csw_fields.tag[1],0x1b1);
USB_POSITION(csw_fields.tag[2],0x1b2);
USB_POSITION(csw_fields.tag[3],0x1b3);
USB_POSITION(csw_fields.residue[0],0x1b4);
USB_POSITION(csw_fields.residue[1],0x1b5);
USB_POSITION(csw_fields.residue[2],0x1b6);
USB_POSITION(csw_fields.residue[3],0x1b7);
USB_POSITION(csw_fields.status,0x1b8);
USB_POSITION(command.cdb[0],0x1bc);
USB_POSITION(command.cdb[1],0x1bd);
USB_POSITION(command.cdb[2],0x1be);
USB_POSITION(command.cdb[3],0x1bf);
USB_POSITION(command.cdb[4],0x1c0);
USB_POSITION(command.cdb[5],0x1c1);
USB_POSITION(command.cdb[6],0x1c2);
USB_POSITION(command.cdb[7],0x1c3);
USB_POSITION(command.cdb[8],0x1c4);
USB_POSITION(command.cdb[9],0x1c5);
USB_POSITION(command.cdb[10],0x1c6);
USB_POSITION(command.cdb[11],0x1c7);
USB_POSITION(data_state,0x32);
#undef USB_POSITION
/* Byte-wide reads of multi-byte protocol values on the little-endian CPU. */
#define USB_LOW_BYTE(member) (native_usb_device_ram.bytes[offsetof(UsbDeviceFields,member)])
_Static_assert(sizeof(UsbLatchedInterrupts)==33 && sizeof(UsbEndpointStateBytes)==4,"USB byte groups");
_Static_assert(sizeof(UsbCommandBlockBytes)==32 && sizeof(UsbCommandStatusBytes)==16,"USB transport records");
_Static_assert(offsetof(UsbDeviceFields,ep_length[1])==0x184 && offsetof(UsbDeviceFields,ep_length[2])==0x186,"USB length low bytes");
#endif
