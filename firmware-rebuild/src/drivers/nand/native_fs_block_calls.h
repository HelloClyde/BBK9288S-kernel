/* SPDX-License-Identifier: Apache-2.0
 * Original 9288S sector calls. R6 through R9 carry the drive, logical
 * sector, count and C33 buffer address. The filesystem returns signed
 * status. The USB adapter exposes that word as unsigned to the transport.
 */
#ifndef NATIVE_FS_BLOCK_CALLS_H
#define NATIVE_FS_BLOCK_CALLS_H
#include "native_fs_physical_io.h"

enum { FS_SECTOR_BYTES=512u, FS_PREFIX_SECTORS=256u };
int native_fs_block_read(unsigned drive, unsigned sector, unsigned count,
                         native_fs_buffer_address output);
int native_fs_block_write(unsigned drive, unsigned sector, unsigned count,
                          native_fs_buffer_address input);
int native_fs_refresh_cache(void);

unsigned native_usb_BlockReadCAdapter(unsigned drive, unsigned sector, unsigned count,
                                      native_fs_buffer_address output);
unsigned native_usb_BlockWriteCAdapter(unsigned drive, unsigned sector, unsigned count,
                                       native_fs_buffer_address input);
unsigned native_usb_raw_read(unsigned drive, unsigned sector, unsigned count,
                             native_fs_buffer_address output);
unsigned native_usb_raw_write(unsigned drive, unsigned sector, unsigned count,
                              native_fs_buffer_address input);

_Static_assert(__builtin_types_compatible_p(__typeof__(&native_fs_block_read),
               int(*)(unsigned,unsigned,unsigned,unsigned)) &&
               __builtin_types_compatible_p(__typeof__(&native_fs_block_write),
               int(*)(unsigned,unsigned,unsigned,unsigned)),"signed block read/write ABI");
typedef unsigned (*native_usb_sector_proc)(unsigned, unsigned, unsigned,
                                           native_fs_buffer_address);
#define USB_SECTOR_ABI(fn) \
    _Static_assert(__builtin_types_compatible_p(__typeof__(&(fn)),native_usb_sector_proc), \
                   #fn " requires four C33 words and unsigned status")
USB_SECTOR_ABI(native_usb_BlockReadCAdapter);
USB_SECTOR_ABI(native_usb_BlockWriteCAdapter);
USB_SECTOR_ABI(native_usb_raw_read);
USB_SECTOR_ABI(native_usb_raw_write);
#undef USB_SECTOR_ABI
#endif
