/* SPDX-License-Identifier: Apache-2.0
 * Fixed peripheral byte lanes observed in the original USB paths.
 * Names describe use by the recovered drivers. Gaps have no inferred role.
 * Never combine high/low byte reads or writes into larger transactions.
 */
#ifndef NATIVE_USB_PORTS_H
#define NATIVE_USB_PORTS_H
struct UsbInterruptBytes {
    unsigned char summary, device, endpoint, transfer, bus;
    unsigned char reserved05[2], ep0, data[3], reserved0b[5];
};
struct UsbSetupBytes {
    unsigned char request_type, request;
    unsigned char value_low, value_high;
    unsigned char index_low, index_high;
    unsigned char length_low, length_high;
};
struct UsbEndpointBytes {
    unsigned char size_high, size_low, address, reserved;
};
struct UsbPortBytes {
    struct UsbInterruptBytes irq, mask;
    unsigned char reserved20, control21, line_status, control23, control24;
    unsigned char sequence, pipe_reset, reserved27[9];
    struct UsbSetupBytes setup;
    unsigned char device_address, ep0_command, ep0_in, ep0_out;
    unsigned char reserved3c[3], control3f;
    unsigned char endpoint_control[3], reserved43[13];
    struct UsbEndpointBytes endpoint[3];
    unsigned char reserved5c[20], buffer_config[16];
    unsigned char fifo_address_high, fifo_address_low, fifo_control, fifo_data;
    unsigned char fifo_count_high, fifo_count_low, reserved86[2];
    unsigned char descriptor_high, descriptor_low, ep0_count_high, ep0_count_low;
    unsigned char reserved8c[3], descriptor_data;
    unsigned char dma_mode, dma_direction, dma_control, reserved93;
    unsigned char dma_cfg94, dma_cfg95, reserved96, dma_cfg97, reserved98[4];
    unsigned char dma_count[4];
};
/* Use a volatile byte lvalue for both fixed and indexed register access. */
#define USB_IO(field) (*(volatile unsigned char *)(0x01000000u+__builtin_offsetof(struct UsbPortBytes,field)))
_Static_assert(sizeof(struct UsbPortBytes)==0xa0,"USB register span");
#define USB_BYTE_AT(a,field) _Static_assert(__builtin_offsetof(struct UsbPortBytes,field)==(a) && sizeof(USB_IO(field))==1,#field)
USB_BYTE_AT(0x00,irq.summary);
USB_BYTE_AT(0x01,irq.device);
USB_BYTE_AT(0x02,irq.endpoint);
USB_BYTE_AT(0x03,irq.transfer);
USB_BYTE_AT(0x04,irq.bus);
USB_BYTE_AT(0x07,irq.ep0);
USB_BYTE_AT(0x08,irq.data[0]);
USB_BYTE_AT(0x09,irq.data[1]);
USB_BYTE_AT(0x0a,irq.data[2]);
USB_BYTE_AT(0x10,mask.summary);
USB_BYTE_AT(0x11,mask.device);
USB_BYTE_AT(0x12,mask.endpoint);
USB_BYTE_AT(0x13,mask.transfer);
USB_BYTE_AT(0x14,mask.bus);
USB_BYTE_AT(0x17,mask.ep0);
USB_BYTE_AT(0x18,mask.data[0]);
USB_BYTE_AT(0x19,mask.data[1]);
USB_BYTE_AT(0x1a,mask.data[2]);
USB_BYTE_AT(0x21,control21);
USB_BYTE_AT(0x22,line_status);
USB_BYTE_AT(0x23,control23);
USB_BYTE_AT(0x24,control24);
USB_BYTE_AT(0x25,sequence);
USB_BYTE_AT(0x26,pipe_reset);
USB_BYTE_AT(0x30,setup.request_type);
USB_BYTE_AT(0x31,setup.request);
USB_BYTE_AT(0x32,setup.value_low);
USB_BYTE_AT(0x33,setup.value_high);
USB_BYTE_AT(0x34,setup.index_low);
USB_BYTE_AT(0x35,setup.index_high);
USB_BYTE_AT(0x36,setup.length_low);
USB_BYTE_AT(0x37,setup.length_high);
USB_BYTE_AT(0x38,device_address);
USB_BYTE_AT(0x39,ep0_command);
USB_BYTE_AT(0x3a,ep0_in);
USB_BYTE_AT(0x3b,ep0_out);
USB_BYTE_AT(0x3f,control3f);
USB_BYTE_AT(0x40,endpoint_control[0]);
USB_BYTE_AT(0x41,endpoint_control[1]);
USB_BYTE_AT(0x42,endpoint_control[2]);
USB_BYTE_AT(0x50,endpoint[0].size_high);
USB_BYTE_AT(0x51,endpoint[0].size_low);
USB_BYTE_AT(0x52,endpoint[0].address);
USB_BYTE_AT(0x54,endpoint[1].size_high);
USB_BYTE_AT(0x55,endpoint[1].size_low);
USB_BYTE_AT(0x56,endpoint[1].address);
USB_BYTE_AT(0x58,endpoint[2].size_high);
USB_BYTE_AT(0x59,endpoint[2].size_low);
USB_BYTE_AT(0x5a,endpoint[2].address);
USB_BYTE_AT(0x70,buffer_config[0]);
USB_BYTE_AT(0x71,buffer_config[1]);
USB_BYTE_AT(0x72,buffer_config[2]);
USB_BYTE_AT(0x73,buffer_config[3]);
USB_BYTE_AT(0x74,buffer_config[4]);
USB_BYTE_AT(0x75,buffer_config[5]);
USB_BYTE_AT(0x76,buffer_config[6]);
USB_BYTE_AT(0x77,buffer_config[7]);
USB_BYTE_AT(0x78,buffer_config[8]);
USB_BYTE_AT(0x79,buffer_config[9]);
USB_BYTE_AT(0x7a,buffer_config[10]);
USB_BYTE_AT(0x7b,buffer_config[11]);
USB_BYTE_AT(0x7c,buffer_config[12]);
USB_BYTE_AT(0x7d,buffer_config[13]);
USB_BYTE_AT(0x7e,buffer_config[14]);
USB_BYTE_AT(0x7f,buffer_config[15]);
USB_BYTE_AT(0x80,fifo_address_high);
USB_BYTE_AT(0x81,fifo_address_low);
USB_BYTE_AT(0x82,fifo_control);
USB_BYTE_AT(0x83,fifo_data);
USB_BYTE_AT(0x84,fifo_count_high);
USB_BYTE_AT(0x85,fifo_count_low);
USB_BYTE_AT(0x88,descriptor_high);
USB_BYTE_AT(0x89,descriptor_low);
USB_BYTE_AT(0x8a,ep0_count_high);
USB_BYTE_AT(0x8b,ep0_count_low);
USB_BYTE_AT(0x8f,descriptor_data);
USB_BYTE_AT(0x90,dma_mode);
USB_BYTE_AT(0x91,dma_direction);
USB_BYTE_AT(0x92,dma_control);
USB_BYTE_AT(0x94,dma_cfg94);
USB_BYTE_AT(0x95,dma_cfg95);
USB_BYTE_AT(0x97,dma_cfg97);
USB_BYTE_AT(0x9c,dma_count[0]);
USB_BYTE_AT(0x9d,dma_count[1]);
USB_BYTE_AT(0x9e,dma_count[2]);
USB_BYTE_AT(0x9f,dma_count[3]);
#undef USB_BYTE_AT
#endif
