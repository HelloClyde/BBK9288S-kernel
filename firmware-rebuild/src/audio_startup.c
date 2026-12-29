/* SPDX-License-Identifier: Apache-2.0
 * Codec startup, 0208ab82 / 0208b10e / 0208b05e.
 * Register transitions and polling counts use the stock sequence.
 * C delay loops preserve iteration counts, not instruction timing.
 */
#include "native_audio_registers.h"
#include "native_audio_levels.h"
#include "native_audio_ram.h"
#include "native_audio_startup.h"
#include "native_runtime_integer.h"
#define AUDIO_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define WORD(a) (*(volatile unsigned *)(a))
#define HALF(a) (*(volatile unsigned short *)(a))
#define BYTE(a) (*(volatile unsigned char *)(a))
#define ENABLED WORD(NATIVE_AUDIO_RAM_DRIVER_ENABLED)
#define CONTROL BBK_IO_LATCHES[0]

static inline __attribute__((always_inline)) int ready(void)
{
    unsigned remaining=8000000;
    while (remaining && !(C33_PORTS.pins[1]&8u)) remaining--;
    return remaining!=0;
}
static inline __attribute__((always_inline)) void wait_tx(void)
{
    while (!(BBK_AUDIO_LINK.status&16u)) {}
}
static inline __attribute__((always_inline)) void transmit(unsigned value)
{
    wait_tx();
    BBK_AUDIO_LINK.transmit=(unsigned short)value;
}

AUDIO_FN(native_audio_SendRegister)
int native_audio_SendRegister(unsigned reg,unsigned value)
{
    if (!ENABLED) return 0;
    CONTROL&=(unsigned char)~2u;
    transmit(2);
    transmit((unsigned)(signed char)reg);
    transmit((value>>8)&255u);
    transmit(value&255u);
    wait_tx();
    for (volatile unsigned delay=0;delay<20;delay++) {}
    int ok=ready();
    CONTROL|=2u;
    return ok ? 0 : -1;
}

AUDIO_FN(native_audio_ResetHardware)
int native_audio_ResetHardware(void)
{
    BBK_RAIL_OUTPUT[6]&=(unsigned char)~128u;
    native_audio_ControlDelay(10);
    CONTROL&=(unsigned char)~4u;
    CONTROL|=2u;
    CONTROL|=1u;
    native_audio_ControlDelay(10);
    CONTROL|=4u;
    native_audio_ControlDelay(10);
    BBK_AUDIO_LINK.control|=1u;
    if (!ready()) return -1;
    if (native_audio_SendRegister(3,0x83e8u)==-1) return -1;
    if (!ready()) return -1;
    ENABLED=1;
    unsigned volume=native_runtime_signed_divide(WORD(NATIVE_AUDIO_RAM_DRIVER_VOLUME)*AUDIO_LEVEL_STEPS,AUDIO_LEVEL_RESTORE_DIVISOR);
    (void)native_audio_SendRegister(AUDIO_LEVEL_REGISTER,native_audio_level_word(BBK_ROM_AUDIO_MIXER_VOLUME,volume));
    CONTROL&=(unsigned char)~1u;
    transmit(0);
    transmit(0);
    transmit(0);
    wait_tx();
    CONTROL|=1u;
    return 0;
}

AUDIO_FN(native_audio_InitializeHardware)
int native_audio_InitializeHardware(void)
{
    if (ENABLED) {
        C33_TIMERS[4].control&=(unsigned char)~1u;
        C33_CLOCKS[11]&=(unsigned char)~8u;
        WORD(NATIVE_AUDIO_RAM_DRIVER_SHUTDOWN_COUNT)=0;
        WORD(NATIVE_AUDIO_RAM_DRIVER_SHUTTING_DOWN)=0;
        return 0;
    }
    BBK_IO_SELECTORS[0]&=0x3fu;
    C33_PORTS.pins[0]&=(unsigned char)~8u;
    C33_PORTS.pins[2]&=(unsigned char)~8u;
    C33_INTERRUPT.enable[0]&=(unsigned char)~8u;
    C33_INTERRUPT.priority[1]&=0x8fu;
    C33_INTERRUPT.priority[1]|=0x40u;
    C33_PORTS.select[6]&=0x3fu;
    C33_PORTS.select[6]|=0x80u;
    C33_PORTS.select[8]|=8u;
    C33_PORTS.select[9]|=8u;
    C33_INTERRUPT.flags[0]=8u;
    BBK_IO_SELECTORS[6]=0x54u;
    BBK_AUDIO_LINK.control=0;
    BBK_AUDIO_LINK.control|=0x1c00u;
    BBK_AUDIO_LINK.control|=0x20u;
    BBK_AUDIO_LINK.control|=2u;
    BBK_AUDIO_LINK.setup=0;
    C33_CLOCKS[11]=7;
    C33_TIMERS[4].control=0;
    C33_INTERRUPT.enable[4]&=0xf3u;
    C33_INTERRUPT.priority[8]&=0xf0u;
    C33_INTERRUPT.priority[8]|=6u;
    C33_INTERRUPT.flags[4]|=12u;
    C33_INTERRUPT.enable[4]|=12u;
    C33_INTERRUPT.route[1]&=0x3fu;
    C33_INTERRUPT.route[5]&=0x3fu;
    C33_TIMERS[4].first=0xffffu;
    C33_TIMERS[4].second=0x0f42u;
    C33_TIMERS[4].control|=2u;
    return native_audio_ResetHardware()==-1 ? -1 : 0;
}
