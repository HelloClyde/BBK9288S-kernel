/* SPDX-License-Identifier: Apache-2.0
 * The SDK and interrupt senders have distinct entry points with the same
 * argument layout. A clear operation ANDs the old pattern with its mask.
 * In a timed wait the fifth argument remains on the caller's C33 stack.
 */
#ifndef NATIVE_ROS_FLAG_CALLS_H
#define NATIVE_ROS_FLAG_CALLS_H
int native_ros_set_flg(int id, unsigned bits);
int native_ros_iset_flg(int id, unsigned bits);
int native_ros_clr_flg(int id, unsigned mask);
int native_ros_twai_flg(volatile unsigned *output, int id, unsigned requested,
                        unsigned mode, volatile int timeout);
_Static_assert(sizeof(int)==4 && sizeof(unsigned)==4 && sizeof(void *)==4,
               "C33 flag service word sizes");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_ros_set_flg),
                                            __typeof__(&native_ros_iset_flg)),
               "flag setter signatures");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_ros_twai_flg),
               int (*)(volatile unsigned *,int,unsigned,unsigned,int)),
               "volatile output and signed timeout");
#endif
