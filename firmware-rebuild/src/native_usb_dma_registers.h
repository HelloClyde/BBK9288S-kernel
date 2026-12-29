/* SPDX-License-Identifier: Apache-2.0
 * C33 USB DMA register views. The firmware reloads controller_base between
 * operations. Byte and word transactions are distinct even on the same lane.
 */
#ifndef NATIVE_USB_DMA_REGISTERS_H
#define NATIVE_USB_DMA_REGISTERS_H
#include "native_power_registers.h"
union UsbDmaValue {
    unsigned word;
    unsigned char lane[4];
};
struct UsbDmaChannel {
    union UsbDmaValue count, source, destination;
    unsigned char control, reserved, mode;
};
#define USB_BOARD_BASE 0x40000u
#define USB_DMA_PERIPHERAL 0x100000u
/* Compute the MMIO address in the original unsigned address domain before
 * converting to pointers. This preserves the original bus access sequence. */
#define USB_DMA_BYTE(base,member) B8((base)+0x8250u+__builtin_offsetof(struct UsbDmaChannel,member))
#define USB_DMA_WORD(base,member) B32((base)+0x8250u+__builtin_offsetof(struct UsbDmaChannel,member))
#define USB_IRQ_BYTE(base,member) B8((base)+0x260u+__builtin_offsetof(struct native_interrupt_registers,member))
#define USB_PORT_BYTE(base,member) B8((base)+0x2c0u+__builtin_offsetof(struct native_board_ports,member))
/* Keep high byte 0x8253 separate from the low 24-bit transfer count. */
_Static_assert(sizeof(union UsbDmaValue)==4 && sizeof(struct UsbDmaChannel)==16,"USB DMA width");
_Static_assert(__builtin_offsetof(struct UsbDmaChannel,count.lane[3])==3 &&
               __builtin_offsetof(struct UsbDmaChannel,source.word)==4 &&
               __builtin_offsetof(struct UsbDmaChannel,source.lane[3])==7 &&
               __builtin_offsetof(struct UsbDmaChannel,destination.word)==8 &&
               __builtin_offsetof(struct UsbDmaChannel,destination.lane[3])==11 &&
               __builtin_offsetof(struct UsbDmaChannel,control)==12 &&
               __builtin_offsetof(struct UsbDmaChannel,mode)==14,"USB DMA lanes");
_Static_assert(__builtin_offsetof(struct native_interrupt_registers,priority[4])==4 &&
               __builtin_offsetof(struct native_interrupt_registers,enable[1])==17 &&
               __builtin_offsetof(struct native_interrupt_registers,flags[1])==33 &&
               __builtin_offsetof(struct native_interrupt_registers,route[9])==57,"USB IRQ bank offsets");
_Static_assert(__builtin_offsetof(struct native_board_ports,select[0])==0 &&
               __builtin_offsetof(struct native_board_ports,pins[15])==31,"USB board ports");
#endif
