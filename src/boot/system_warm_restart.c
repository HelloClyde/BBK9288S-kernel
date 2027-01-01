/* SPDX-License-Identifier: Apache-2.0
 * Warm restart through the original reset entry. It resets SP/PSR and
 * re-enters system initialization, not a jump directly to the desktop. */
#include "native_retained_ram.h"
#include "native_power_registers.h"
#include "native_gui_connection.h"
#include "native_audio_control.h"
#include "physical_read_cpu.h"

void native_rtc_ClearAlarmIRQ(void);
void native_system_ResetEntry(void);

/* 02008670 is the same CPU-only PSR interrupt-mask template as 02084D46.
 * Save R0, clear IE in PSR and preserve all other bits and registers. */
#include "native_cpu_ie.h"
__attribute__((used)) C33_IE_LEAF(native_system_MaskInterrupts,0)

__attribute__((used,noinline,section(".c_native_system_WarmRestart")))
void native_system_WarmRestart(void)
{
    native_audio_status status;
    if(native_audio_GetStatus(0,&status) && status.IsRunning)
        (void)native_audio_CloseAll();
    native_rtc_ClearAlarmIRQ();
    native_system_MaskInterrupts();
    native_gui_connection_MaskTouchTransition();
    native_gui_connection_DisableInputInterrupts();

    /* Preserve the original interleaving and atomic MMIO bit updates. */
    for(unsigned reg=C33_REG_ADDR(C33_CLOCKS[7]);reg<=C33_REG_ADDR(C33_CLOCKS[12]);++reg)
        physical_atomic_clear(reg,3);
    for(unsigned reg=C33_REG_ADDR(C33_TIMERS[0].control);reg<=C33_REG_ADDR(C33_TIMERS[5].control);reg+=8u)
        physical_atomic_clear(reg,0);
    physical_atomic_clear(C33_REG_ADDR(C33_CLOCKS[13]),3);
    physical_atomic_clear(C33_REG_ADDR(C33_CLOCKS[13]),7);
    physical_atomic_clear(C33_REG_ADDR(C33_TIMERS8[0].control),C33_T8_RUN_BIT);
    physical_atomic_clear(C33_REG_ADDR(BBK_SCAN_TIMER.control),C33_T8_RUN_BIT);
    physical_atomic_clear(C33_REG_ADDR(C33_CLOCKS[14]),3);
    physical_atomic_clear(C33_REG_ADDR(C33_TIMERS8[2].control),C33_T8_RUN_BIT);
    physical_atomic_clear(C33_REG_ADDR(C33_CLOCKS[14]),7);
    physical_atomic_clear(C33_REG_ADDR(C33_TIMERS8[3].control),C33_T8_RUN_BIT);
    physical_atomic_clear(C33_REG_ADDR(C33_CLOCKS[5]),3);
    physical_atomic_clear(C33_REG_ADDR(C33_CLOCK_CHANNELS[20]),0);
    physical_atomic_clear(C33_REG_ADDR(C33_CLOCKS[5]),7);
    physical_atomic_clear(C33_REG_ADDR(C33_LAUNCHER_TIMER[0]),0);
    BBK_RETAINED.boot_marker=0xaau;
    native_system_ResetEntry();
}
