/* SPDX-License-Identifier: Apache-2.0
 * 02007dee is sampled before and after each compressed-word frame.
 * Keep the key tone timer IRQ and its CPU register save/restore separate.
 */
#include "native_audio_registers.h"
#include "native_pointer_state.h"
#include "native_settings_record.h"
#include "native_audio_input.h"
#include "native_gui_power_key_tone.h"
#include "physical_read_cpu.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))

FN(native_audio_SampleInputBits)
unsigned native_audio_SampleInputBits(void)
{
    unsigned low=C33_PORTS.select[1]&0x0fu;
    return low|(C33_PORTS.pins[1]&0x30u);
}

FN(native_gui_power_StopKeyTone)
void native_gui_power_StopKeyTone(void)
{
    physical_atomic_clear(C33_REG_ADDR(C33_TONE_GATE[1]),0);
    physical_atomic_clear(C33_REG_ADDR(C33_CLOCKS[7]),3);
    physical_atomic_clear(C33_REG_ADDR(C33_TIMERS[0].control),0);
    native_input_pointer_state.key_tone=0;
}

FN(native_gui_power_PlayKeyToneIfEnabled)
void native_gui_power_PlayKeyToneIfEnabled(void)
{
    if (native_settings_Record.key_tone)
        native_gui_power_RequestKeyTone(30);
}
