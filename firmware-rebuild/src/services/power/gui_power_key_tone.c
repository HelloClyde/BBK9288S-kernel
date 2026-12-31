/* SPDX-License-Identifier: Apache-2.0
 * Original key tone state, using single-instruction CPU bit operations. */
#include "native_key_scan_ram.h"
#include "native_board_registers.h"
#include "native_pointer_state.h"
#include "physical_read_cpu.h"
#include "native_gui_power_key_tone.h"
#define TONE_FN(n) __attribute__((used,noinline,section(".c_" #n)))
TONE_FN(native_gui_power_InitializeKeyTone)
void native_gui_power_InitializeKeyTone(void)
{
    physical_atomic_clear(C33_REG_ADDR(C33_TIMERS[0].control),3);
    C33_TONE_SETUP=0x96;
    physical_atomic_set(C33_REG_ADDR(C33_TONE_GATE[0]),5);
    physical_atomic_clear(C33_REG_ADDR(C33_TONE_GATE[1]),0);
    physical_atomic_set(C33_REG_ADDR(C33_CLOCKS[7]),3);
    C33_INTERRUPT.priority[6]|=3u;
    physical_atomic_set(C33_REG_ADDR(C33_TIMERS[0].control),1);
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[2]),2);
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.enable[2]),2);
}
TONE_FN(native_gui_power_ConfigureKeyTone)
void native_gui_power_ConfigureKeyTone(unsigned ignored_duration)
{
    (void)ignored_duration;
    C33_CLOCKS[7]&=0xf8u;
    C33_CLOCKS[7]+=4u;
    C33_TIMERS[0].second=250;
    C33_TIMERS[0].first=125;
}
TONE_FN(native_gui_power_StartKeyTone)
void native_gui_power_StartKeyTone(void)
{
    physical_atomic_set(C33_REG_ADDR(C33_TIMERS[0].control),0);
    physical_atomic_set(C33_REG_ADDR(C33_TIMERS[0].control),2);
    physical_atomic_set(C33_REG_ADDR(C33_PORTS.pins[8]),2);
}
TONE_FN(native_gui_power_RequestKeyTone)
void native_gui_power_RequestKeyTone(unsigned raw_duration)
{
    unsigned duration=(unsigned short)raw_duration;
    if(native_input_pointer_state.key_tone)return;
    native_key_tone_ticks=0;
    native_gui_power_InitializeKeyTone();
    native_gui_power_ConfigureKeyTone(duration);
    native_gui_power_StartKeyTone();
    native_input_pointer_state.key_tone=1;
}

__attribute__((used,aligned(4),section(".bss.native_input_pointer_state")))
volatile struct NativePointerState native_input_pointer_state;
