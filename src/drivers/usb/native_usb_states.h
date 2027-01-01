/* SPDX-License-Identifier: Apache-2.0
 * USB device states held in the bytes at 0x2308c31 through 0x2308c36.
 * State names describe the next handler. The state bytes remain volatile
 * unsigned bytes, including for unrecognized hardware values.
 */
#ifndef NATIVE_USB_STATES_H
#define NATIVE_USB_STATES_H
#include "usb_ram.h"

enum native_ep0_state {
    USB_EP0_SETUP = 0,
    USB_EP0_IN_START = 1,
    USB_EP0_IN_WAIT = 2,
    USB_EP0_OUT_WAIT = 3,
    USB_EP0_OUT_READ = 4,
    USB_EP0_COMMIT_OUT = 5,
    USB_EP0_STATUS_START = 6,
    USB_EP0_STATUS_WAIT = 7,
    USB_EP0_IDLE = 8
};

/* The main task dispatches states 0 and 1 only. A SET_FEATURE halt
 * stores 3 in the indexed byte. CLEAR_FEATURE can return it to 2. */
enum native_usb_pipe_state {
    USB_PIPE_START = 0,
    USB_PIPE_WAIT = 1,
    USB_PIPE_IDLE = 2,
    USB_PIPE_HALTED = 3
};

/* The bulk dispatcher and the per-command handshake are distinct.
 * CBI may use a control request in place of a bulk CBW. */
enum native_usb_bulk_phase {
    USB_BULK_WAIT_CBW = 0,
    USB_BULK_DISPATCH = 1,
    USB_BULK_WAIT_DATA = 2,
    USB_BULK_WAIT_CSW = 3
};
enum native_usb_command_state {
    USB_COMMAND_IDLE = 0,
    USB_COMMAND_DATA = 1,
    USB_COMMAND_STATUS = 2,
    USB_COMMAND_RECOVERY = 3
};

#define USB_STATE_BYTE(field,pos) \
    _Static_assert(__builtin_offsetof(UsbDeviceFields,field)==(pos) && \
                   sizeof(USB_DEVICE.field)==1,"USB state byte " #field)
USB_STATE_BYTE(ep0,0x31);
USB_STATE_BYTE(ep_in,0x32);
USB_STATE_BYTE(ep_out,0x33);
USB_STATE_BYTE(cbi,0x34);
USB_STATE_BYTE(bulk_phase,0x35);
USB_STATE_BYTE(bot_state,0x36);
#undef USB_STATE_BYTE
_Static_assert(__builtin_offsetof(UsbDeviceFields,data_state)==0x32 &&
               sizeof(USB_DEVICE.data_state)==3,"CLEAR/SET_FEATURE indexed endpoints");
#endif
