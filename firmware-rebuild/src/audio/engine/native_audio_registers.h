/* SPDX-License-Identifier: Apache-2.0
 * Both driver startup and worker I/O use halfword accesses to this
 * interface. Offset 6 is unobserved. The two control ports and clock
 * routing remain separate from the processor's timer and IRQ banks. */
#ifndef NATIVE_AUDIO_REGISTERS_H
#define NATIVE_AUDIO_REGISTERS_H
#include "native_power_registers.h"
struct BbkAudioLink {
    unsigned short receive,transmit,control,reserved6,setup,status;
};
#define BBK_AUDIO_LINK (*(volatile struct BbkAudioLink *)0x3a0000u)
_Static_assert(sizeof(struct BbkAudioLink)==12 &&
               __builtin_offsetof(struct BbkAudioLink,transmit)==2 &&
               __builtin_offsetof(struct BbkAudioLink,control)==4 &&
               __builtin_offsetof(struct BbkAudioLink,setup)==8 &&
               __builtin_offsetof(struct BbkAudioLink,status)==10,
               "audio halfword interface");
_Static_assert(__builtin_offsetof(struct native_timer_registers,second)==2 &&
               __builtin_offsetof(struct native_interrupt_registers,enable)==16 &&
               __builtin_offsetof(struct native_interrupt_registers,flags)==32 &&
               __builtin_offsetof(struct native_interrupt_registers,route)==48 &&
               __builtin_offsetof(struct native_board_ports,pins)==16,
               "audio timer, interrupt and port byte offsets");
#endif
