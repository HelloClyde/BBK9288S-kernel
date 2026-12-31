/* SPDX-License-Identifier: Apache-2.0
 * The 9288S reports the same status byte through bulk CSW and CBI FIFOs.
 * It is separate from bot_state, which chooses a handshake step.
 */
#ifndef NATIVE_USB_COMMAND_RESULT_H
#define NATIVE_USB_COMMAND_RESULT_H
#include "usb_ram.h"

enum UsbCommandResult {
    USB_RESULT_PASSED = 0,
    USB_RESULT_FAILED = 1,
    USB_RESULT_PHASE_ERROR = 2
};

_Static_assert(offsetof(UsbDeviceFields, status)==0x4c &&
               sizeof(USB_DEVICE.status)==1 &&
               offsetof(UsbDeviceFields, csw_fields.status)==0x1b8,
               "command status and CSW byte");
_Static_assert(offsetof(UsbDeviceFields, command.sense.key)==0x1c8 &&
               offsetof(UsbDeviceFields, command.sense.asc)==0x1c9 &&
               offsetof(UsbDeviceFields, command.sense.ascq)==0x1ca,
               "shared CDB / sense bytes");

/* CDB bytes overlap the sense fields. Preserve each volatile write,
 * including key zero at clear, and publish status after the qualifier. */
static inline __attribute__((always_inline))
void usb_publish_sense(native_u8 key, native_u8 asc, native_u8 qualifier,
                       enum UsbCommandResult result)
{
    USB_DEVICE.command.sense.key = key;
    USB_DEVICE.command.sense.asc = asc;
    USB_DEVICE.command.sense.ascq = qualifier;
    USB_DEVICE.status = result;
}
#endif
