/* SPDX-License-Identifier: Apache-2.0
 * Channel 1 on ROS event flags and channel 1 on ROS mailboxes are
 * independent resources. Queue a mail link before asserting the input bit.
 */
#ifndef NATIVE_SYSTEM_NOTICE_H
#define NATIVE_SYSTEM_NOTICE_H
#include "native_ros_mail_message.h"
enum {
    BBK_INPUT_FLAGS = 1,
    BBK_SYSTEM_MAILBOX = 1,
    BBK_SYSTEM_WAIT_FOREVER = -1,
    BBK_INPUT_PEN = 0x0001,
    BBK_INPUT_KEY = 0x0010,
    BBK_INPUT_TIMER = 0x0100,
    BBK_INPUT_SYSTEM = 0x1000,
    BBK_INPUT_WAKE = BBK_INPUT_PEN | BBK_INPUT_KEY | BBK_INPUT_SYSTEM,
    BBK_INPUT_ALL = BBK_INPUT_WAKE | BBK_INPUT_TIMER,
    BBK_INPUT_ANY = 2,
    BBK_INPUT_ANY_CLEAR = 3,
    BBK_RAW_SYSTEM_NOTICE = 0x20
};
/* clr_flg ANDs the supplied mask with the pending flags. The factory also
 * clears bits outside BBK_INPUT_ALL, including UART events on this channel.
 */
#define BBK_INPUT_KEEP_EXCEPT(bit) (BBK_INPUT_ALL ^ (bit))
_Static_assert(BBK_INPUT_KEEP_EXCEPT(BBK_INPUT_PEN)==0x1110 &&
               BBK_INPUT_KEEP_EXCEPT(BBK_INPUT_KEY)==0x1101 &&
               BBK_INPUT_KEEP_EXCEPT(BBK_INPUT_SYSTEM)==0x0111,
               "input channel clear masks");
/* ROS returns the address of its link. Use address arithmetic because the
 * factory still advances the result of an unsuccessful mailbox receive. */
#define BBK_SYSTEM_PAYLOAD(link_address) ((native_addr32)(link_address)+sizeof(ros_mail_message))
#endif
