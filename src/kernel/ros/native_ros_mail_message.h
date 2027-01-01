/* SPDX-License-Identifier: Apache-2.0
 * The first word belongs to ROS. A producer must set next to zero before
 * sending the message. A queued record is linked in place, never copied.
 */
#ifndef NATIVE_ROS_MAIL_MESSAGE_H
#define NATIVE_ROS_MAIL_MESSAGE_H
#include "native_subsystems.h"
typedef struct ros_mail_message { struct ros_mail_message *next; } ros_mail_message;
_Static_assert(sizeof(ros_mail_message)==4 && __builtin_offsetof(ros_mail_message,next)==0,
               "ROS message link occupies one aligned word");
int native_ros_snd_msg(int id,volatile ros_mail_message *message);
int native_ros_isnd_msg(int id,volatile ros_mail_message *message);
int native_ros_trcv_msg(volatile native_addr32 *output,int id,int timeout);
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_ros_snd_msg),
                                            __typeof__(&native_ros_isnd_msg)),
               "mailbox sender ABI");
#endif
