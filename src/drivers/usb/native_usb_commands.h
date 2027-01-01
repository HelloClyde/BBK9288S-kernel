/* SPDX-License-Identifier: Apache-2.0
 * BOT command bytes seen at the controller boundary. CBW and CSW omit
 * the padding used to align the two RAM objects to four-byte addresses.
 */
#ifndef NATIVE_USB_COMMANDS_H
#define NATIVE_USB_COMMANDS_H
#include "native_usb_states.h"
enum native_usb_scsi_opcode {
    USB_SCSI_TEST_UNIT_READY       = 0x00,
    USB_SCSI_REQUEST_SENSE         = 0x03,
    USB_SCSI_INQUIRY               = 0x12,
    USB_SCSI_START_STOP_UNIT       = 0x1b,
    USB_SCSI_SEND_DIAGNOSTIC       = 0x1d,
    USB_SCSI_PREVENT_ALLOW_REMOVAL = 0x1e,
    USB_SCSI_READ_FORMAT_CAPACITY  = 0x23,
    USB_SCSI_READ_CAPACITY_10      = 0x25,
    USB_SCSI_READ_10               = 0x28,
    USB_SCSI_WRITE_10              = 0x2a,
    USB_SCSI_SEEK_10               = 0x2b,
    USB_SCSI_VERIFY_10             = 0x2f,
    USB_SCSI_MODE_SELECT_10        = 0x55,
    USB_SCSI_MODE_SENSE_10         = 0x5a
};
enum {
    USB_CBW_LENGTH = __builtin_offsetof(UsbCommandBlockBytes,pad),
    USB_CSW_LENGTH = __builtin_offsetof(UsbCommandStatusBytes,pad),
    USB_CBI_COMMAND_BYTES = sizeof(USB_DEVICE.command.sense.command)
};
_Static_assert(USB_CBW_LENGTH==31 && USB_CSW_LENGTH==13 &&
               USB_CBI_COMMAND_BYTES==12 && sizeof(USB_DEVICE.command.cdb)==16,
               "mass storage transfer sizes");
#endif
