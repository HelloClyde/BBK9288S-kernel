/* SPDX-License-Identifier: Apache-2.0
 * SCSI response bytes as transferred by the 9288S. Multibyte numbers
 * are big-endian on the wire. Keep each volatile byte load and store.
 */
#ifndef NATIVE_USB_SCSI_RECORDS_H
#define NATIVE_USB_SCSI_RECORDS_H
#include "usb_transport_abi.h"
#include "native_usb_commands.h"

typedef struct {
    u8 response, obsolete, key, information[4], additional_length;
    u8 command_info[4], asc, ascq, unit_code, specific[3];
} UsbScsiFixedSense;
typedef struct { u8 last_lba[4], block_bytes[4]; } UsbScsiCapacity;
typedef struct { u8 blocks[4], code, block_bytes[3]; } UsbScsiFormatDescriptor;
typedef struct {
    u8 reserved[3], list_bytes;
    UsbScsiFormatDescriptor current, alternate;
} UsbScsiFormats;
typedef struct {
    u8 device[8], vendor[8], product[16], revision[4];
} UsbScsiInquiry;
typedef struct { u8 code, bytes; } UsbScsiPageHeader;
typedef struct { UsbScsiPageHeader header; u8 parameters[10]; } UsbScsiModePage;
typedef struct { UsbScsiModePage read_error, caching, removable; } UsbScsiModePages;
typedef struct { UsbScsiModePages defaults, changeable; } UsbScsiModeBanks;
typedef struct {
    u8 length[2], medium, device, reserved[2], descriptor_length[2];
} UsbScsiModeHeader;

enum {
    SCSI_DATA_OUT=0, SCSI_DATA_IN=1, SCSI_NO_DATA=255,
    SCSI_PAGE_ALL=0x3f, SCSI_PAGE_CONTROL=0xc0,
    SCSI_CHANGEABLE=0x40, SCSI_SAVED=0xc0,
    SCSI_PAGE_COUNT=sizeof(UsbScsiModePages)/sizeof(UsbScsiModePage),
    SCSI_MODE_HEADER_BYTES=sizeof(UsbScsiModeHeader),
    SCSI_MODE_LENGTH_OFFSET=offsetof(UsbScsiModeHeader,length[1]),
    SCSI_MODE_LENGTH_EXTRA=sizeof(UsbScsiModeHeader)-sizeof(((UsbScsiModeHeader*)0)->length),
    SCSI_PAGE_HEADER_BYTES=sizeof(UsbScsiPageHeader),
    SCSI_PAGE_LENGTH_OFFSET=offsetof(UsbScsiPageHeader,bytes),
    SCSI_PAGE_MASK_OFFSET=offsetof(UsbScsiModeBanks,changeable)
};
_Static_assert(sizeof(UsbScsiFixedSense)==18 && offsetof(UsbScsiFixedSense,asc)==12 &&
               sizeof(UsbScsiCapacity)==8 && sizeof(UsbScsiFormats)==20 &&
               offsetof(UsbScsiFormats,alternate)==12,"SCSI response sizes");
_Static_assert(sizeof(UsbScsiInquiry)==36 && sizeof(UsbScsiModeBanks)==72 &&
               SCSI_PAGE_COUNT==3 && SCSI_PAGE_MASK_OFFSET==36 &&
               SCSI_MODE_HEADER_BYTES==8 && SCSI_MODE_LENGTH_EXTRA==6 &&
               SCSI_MODE_LENGTH_OFFSET==1 && SCSI_PAGE_LENGTH_OFFSET==1,
               "ROM pages and MODE SELECT/SENSE header");
/* Address fields by their wire offsets, without overlaying a native
 * integer struct on the volatile BOT byte buffer. */
#define SCSI_BYTE(type,member) BOT.data[offsetof(type,member)]
#endif
