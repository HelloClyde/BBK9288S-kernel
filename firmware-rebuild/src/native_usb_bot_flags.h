/* SPDX-License-Identifier: Apache-2.0
 * Command, media and transfer flags occupy separate volatile bytes.
 * CBW direction is bit 7 on the wire, bit 6 in the transfer state.
 */
#ifndef NATIVE_USB_BOT_FLAGS_H
#define NATIVE_USB_BOT_FLAGS_H

enum native_usb_command_flags {
    USB_COMMAND_READY = 1,
    USB_COMMAND_WAITING_FOR_CBW = 2
};
enum native_usb_bot_io {
    USB_BOT_TRANSFER_COMPLETE = 1,
    USB_BOT_DIRECTION_SHIFT = 6,
    USB_BOT_DATA_IN = 1 << USB_BOT_DIRECTION_SHIFT,
    USB_BOT_USE_DMA = 0x80
};
enum native_usb_bot_media { USB_BOT_REPORT_RESET = 1 };
enum native_usb_cbw_flags { USB_CBW_DIRECTION_IN = 0x80 };

/* The firmware preserves the other bits of every status byte. */
#define USB_CLEAR_BITS8(bits) ((unsigned char)~(bits))
_Static_assert(USB_CLEAR_BITS8(USB_COMMAND_READY | USB_COMMAND_WAITING_FOR_CBW)==0xfc,
               "command bits");
_Static_assert(USB_CLEAR_BITS8(USB_BOT_TRANSFER_COMPLETE | USB_BOT_DATA_IN | USB_BOT_USE_DMA)==0x3e,
               "transfer bits");

/* Address and count registers retain different numbers of mode bits. */
#define USB_DMA_ADDRESS_BITS 0x0fffffffu
#define USB_DMA_COUNT_BITS   0x00ffffffu
#define USB_DMA_MEMORY_MODE  0x30
#endif
