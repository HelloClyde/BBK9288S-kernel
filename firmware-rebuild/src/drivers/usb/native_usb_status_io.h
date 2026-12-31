/* SPDX-License-Identifier: Apache-2.0
 * A READ CAPACITY request sets the storage byte observed by the USB task.
 * Keep one volatile byte within the shared storage owner.
 * The independent status GPIO remains a byte-wide read/modify/write port.
 */
#ifndef NATIVE_USB_STATUS_IO_H
#define NATIVE_USB_STATUS_IO_H
#include "native_boot_io.h"
#include "native_usb_dma_registers.h"
#define USB_STATUS_GPIO (*(volatile unsigned char *)(USB_BOARD_BASE+0x301u))
_Static_assert(sizeof(native_boot_ram_storage.read_capacity)==1 &&
               __builtin_offsetof(struct StorageState,read_capacity)==0x74,
               "USB capacity event byte");
_Static_assert(sizeof(USB_STATUS_GPIO)==1 && (unsigned)&USB_STATUS_GPIO==0x40301u,
               "status GPIO read/write lane");
#endif
