/* SPDX-License-Identifier: Apache-2.0
 * SETUP packet and ROM descriptors. Keep every volatile byte read in
 * source order, including repeated reads of the same register.
 */
#ifndef NATIVE_USB_SETUP_H
#define NATIVE_USB_SETUP_H
#include "native_usb_commands.h"

enum native_usb_device_state {
    USB_DEFAULT_STATE = 0,
    USB_ADDRESSED_STATE = 1,
    USB_CONFIGURED_STATE = 2
};
enum native_usb_interface_kind {
    USB_BOT_INTERFACE = 0,
    USB_CBI_INTERFACE = 1
};
enum native_usb_setup_field {
    USB_SETUP_IN = 0x80, USB_SETUP_TYPE_MASK = 0x60,
    USB_SETUP_STANDARD = 0, USB_SETUP_CLASS = 0x20, USB_SETUP_VENDOR = 0x40,
    USB_RECIPIENT_MASK = 0x1f, USB_TO_DEVICE = 0,
    USB_TO_INTERFACE = 1, USB_TO_ENDPOINT = 2
};
enum native_usb_standard_request {
    USB_REQ_GET_STATUS = 0, USB_REQ_CLEAR_FEATURE = 1, USB_REQ_SET_FEATURE = 3,
    USB_REQ_SET_ADDRESS = 5, USB_REQ_GET_DESCRIPTOR = 6,
    USB_REQ_GET_CONFIGURATION = 8, USB_REQ_SET_CONFIGURATION = 9,
    USB_REQ_GET_INTERFACE = 10, USB_REQ_SET_INTERFACE = 11,
    USB_REQ_SYNCH_FRAME = 12
};
enum native_usb_class_request {
    USB_REQ_ADSC = 0, USB_REQ_GET_MAX_LUN = 0xfe, USB_REQ_BOT_RESET = 0xff
};
enum native_usb_vendor_request { USB_REQ_VENDOR_OUT = 6, USB_REQ_VENDOR_IN = 7 };
enum native_usb_descriptor_type {
    USB_DESC_DEVICE = 1, USB_DESC_CONFIGURATION = 2, USB_DESC_STRING = 3
};
enum {
    USB_PROTO_BOT = 0x50, USB_REMOTE_WAKEUP = 1, USB_TEST_MODE = 2,
    USB_CONFIG_CAN_WAKE = 0x20, USB_DIAG_SELF_TEST = 4
};

/* Descriptor ROM uses padding and a pointer that are absent on the
 * wire. Use these fields to address the original byte arrays. The
 * alternate interface may also be passed an externally supplied index.
 */
typedef struct {
    native_u8 length, type, usb_low, usb_high;
    native_u8 device_class, subclass, protocol, ep0_max_packet;
    native_u8 vendor_low, vendor_high, product_low, product_high;
    native_u8 release_low, release_high, manufacturer, product;
    native_u8 serial_number, configurations, padding[2];
} UsbRomDevice;
typedef struct {
    native_u8 length, type;
} UsbStringHeader;
#define USB_DEVICE_DESCRIPTOR_BYTE(member) native_usb_device_descriptor[offsetof(UsbRomDevice,member)]
#define USB_STRING_BYTE(ptr,member) ((ptr)[offsetof(UsbStringHeader,member)])
_Static_assert(sizeof(UsbRomDevice)==20 && offsetof(UsbRomDevice,length)==0 &&
               offsetof(UsbRomDevice,ep0_max_packet)==7 &&
               offsetof(UsbRomDevice,padding)==18,"device descriptor ROM and wire sizes");
_Static_assert(sizeof(UsbStringHeader)==2 && offsetof(UsbStringHeader,length)==0,
               "string descriptor wire header");
typedef struct {
    native_u8 length, type, address, attributes;
    native_u8 packet_low, packet_high, interval, padding;
} UsbRomEndpoint;
typedef struct {
    native_u8 length, type, total_low, total_high, interfaces;
    native_u8 value, string_index, attributes, max_power, padding[3];
    UsbRomEndpoint endpoint[2];
} UsbRomConfiguration;
typedef struct {
    native_u8 length, type, number, alternate, endpoint_count;
    native_u8 interface_class, subclass, protocol, string_index, padding[3];
    native_u32 endpoints;
} UsbRomAlternate;
#define USB_CONFIG_BYTE(member) native_usb_config_descriptor[offsetof(UsbRomConfiguration,member)]
#define USB_ALT_BYTE(ptr,member) ((ptr)[offsetof(UsbRomAlternate,member)])
#define USB_EP_BYTE(ptr,index,member) ((ptr)[(index)*sizeof(UsbRomEndpoint)+offsetof(UsbRomEndpoint,member)])
_Static_assert(sizeof(UsbRomConfiguration)==28 &&
               offsetof(UsbRomConfiguration,total_low)==2 &&
               offsetof(UsbRomConfiguration,total_high)==3 &&
               offsetof(UsbRomConfiguration,attributes)==7 &&
               offsetof(UsbRomConfiguration,endpoint)==12,"configuration ROM view");
_Static_assert(sizeof(UsbRomAlternate)==16 &&
               offsetof(UsbRomAlternate,endpoint_count)==4 &&
               offsetof(UsbRomAlternate,protocol)==7 &&
               offsetof(UsbRomAlternate,endpoints)==12,"alternate ROM view");
_Static_assert(sizeof(UsbRomEndpoint)==8 &&
               offsetof(UsbRomEndpoint,address)==2 &&
               offsetof(UsbRomEndpoint,packet_low)==4 &&
               offsetof(UsbRomEndpoint,packet_high)==5,"endpoint ROM view");
_Static_assert(offsetof(UsbDeviceFields,command.cdb[2])==0x1be &&
               offsetof(UsbDeviceFields,command.cdb)+USB_CBI_COMMAND_BYTES==0x1c8,
               "diagnostic bytes stop before sense data");
#endif
