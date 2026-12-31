/* SPDX-License-Identifier: Apache-2.0
 * ROS flag 2 belongs to the USB task. Bit zero is raised by the USB
 * collector. The other three accepted bits have no independently
 * identified producer here, so the original wait set stays intact.
 */
#ifndef NATIVE_USB_WAIT_H
#define NATIVE_USB_WAIT_H
#include "native_ros_flag_calls.h"
#include "native_system_notice.h"
enum native_usb_task_signal {
    BBK_USB_TASK_FLAGS = 2,
    BBK_USB_IRQ_PENDING = 1,
    BBK_USB_WAIT_MASK = 0x1111,
    BBK_USB_WAIT_ANY = 2,
    BBK_USB_RETAIN_FLAGS = BBK_USB_WAIT_MASK & ~BBK_USB_IRQ_PENDING
};
/* ROS clr_flg ANDs the pending pattern with its argument. The stock
 * task retains these three bits, even when a timed wait returns an error.
 */
_Static_assert(BBK_USB_RETAIN_FLAGS == 0x1110 && BBK_SYSTEM_WAIT_FOREVER == -1,
               "USB event pattern and signed stack timeout");
#endif
