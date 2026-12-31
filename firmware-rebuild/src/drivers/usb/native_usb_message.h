/* SPDX-License-Identifier: Apache-2.0 */
#ifndef BBK_NATIVE_USB_MESSAGE_H
#define BBK_NATIVE_USB_MESSAGE_H
#include "native_subsystems.h"
#include "native_system_notice.h"
enum {
    BBK_USB_ATTACH_COMMAND = 0x70,
    BBK_USB_DETACH_COMMAND = 0x71,
    BBK_USB_NO_REPLY = 0xff,
    BBK_USB_NOTICE_FAMILY = 3,
    BBK_USB_ATTACHED = 3,
    BBK_USB_DETACHED = 4,
    BBK_USB_WINDOW_ATTACH = 0x831,
    BBK_USB_WINDOW_DETACH = 0x832
};
/* The USB task copies ten bytes, then passes a pointer to the preceding
 * queue link. Two bytes of padding on each side are never copied. */
typedef struct {
    native_u8 payload[8], family, event;
} UsbMessageFields;
typedef struct {
    UsbMessageFields source;
    native_u8 reserved[2];
    ros_mail_message link;
    UsbMessageFields delivered;
    native_u8 tail[2];
} UsbNotice;
typedef struct {
    native_u8 command, pending, reserved[2];
    native_u8 reply, reply_ready, accepted, reserved7;
    native_u32 write_lba, write_count;
    UsbNotice connect, disconnect;
} UsbSession;
_Static_assert(offsetof(UsbNotice,link)==12 && offsetof(UsbNotice,delivered)==16 &&
               offsetof(UsbNotice,delivered.family)==24 && offsetof(UsbNotice,delivered.event)==25,
               "ROS links precede the delivered USB payload");
_Static_assert(offsetof(UsbNotice,delivered)==BBK_SYSTEM_PAYLOAD(offsetof(UsbNotice,link)),
               "USB message follows its link directly");
_Static_assert(offsetof(UsbMessageFields,family)==8 && offsetof(UsbMessageFields,event)==9,
               "GUI USB packet fields");
_Static_assert(sizeof(UsbMessageFields)==10 && sizeof(UsbNotice)==28,"USB event payload");
_Static_assert(offsetof(UsbSession,write_lba)==8 && offsetof(UsbSession,write_count)==12,"write handoff");
_Static_assert(offsetof(UsbSession,connect)==16 && offsetof(UsbSession,disconnect)==44,"USB notices");
_Static_assert(offsetof(UsbSession,connect.link)==28 && offsetof(UsbSession,disconnect.link)==56,"event link");
_Static_assert(offsetof(UsbSession,connect.delivered)==32 && offsetof(UsbSession,disconnect.delivered)==60,"copied event");
_Static_assert(sizeof(UsbSession)==72 && offsetof(UsbSession,disconnect.source.event)==53,"USB session");
extern volatile UsbSession native_usb_storage_state;
#define USB_SESSION native_usb_storage_state
#endif
