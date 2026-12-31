/* SPDX-License-Identifier: Apache-2.0
 * ROS returns the address of the queue link. Its following ten bytes are
 * the packet copied by ProcessPacket. The foreground event loop initializes
 * its output word, while the power dialog supplies its own existing slot.
 * Preserve the unconditional dispatch after trcv_msg at both call sites.
 */
#ifndef NATIVE_GUI_CONNECTION_MAIL_H
#define NATIVE_GUI_CONNECTION_MAIL_H
#include "native_gui_connection.h"
#include "native_usb_message.h"
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_connection_ProcessPacket),
                                           void (*)(native_addr32)),
               "ProcessPacket receives a single C33 payload address");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_ros_trcv_msg),
                                           int (*)(volatile native_addr32 *, int, int)),
               "mailbox output word and signed wait limit");
static inline __attribute__((always_inline)) void
native_gui_connection_ReceiveNotice(volatile native_addr32 *link)
{
    (void)native_ros_trcv_msg(link, BBK_SYSTEM_MAILBOX, BBK_SYSTEM_WAIT_FOREVER);
    native_gui_connection_ProcessPacket(BBK_SYSTEM_PAYLOAD(*link));
}
#endif
