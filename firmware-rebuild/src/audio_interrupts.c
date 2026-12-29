/* SPDX-License-Identifier: Apache-2.0
 * Stock vector 46 (audio interval) and 19 (audio device).
 * The common ROS interrupt frame owns the interrupted CPU state. Only
 * the hardware entry/exit and the atomic MMIO acknowledgement need ISA
 * primitives. The flag IDs, counter rollover and shutdown are C logic.
 */
#include "native_ros_flag_calls.h"
#include "native_audio_registers.h"
#include "native_interrupt_entry.h"
#include "native_audio_ram.h"
#include "native_audio_worker_playback.h"
#include "native_audio_control.h"
#include "physical_read_cpu.h"



C33_IRQ_BODY(native_audio_PlaybackTimerIRQ)
void native_audio_PlaybackTimerIRQ_body(void)
{
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[4]),2);
    if (AUDIO_WORD(NATIVE_AUDIO_RAM_DRIVER_SHUTTING_DOWN)) {
        native_audio_ShutdownStep();
        return;
    }

    /* The original signed comparison uses the incremented value in R5.
     * Do the addition as unsigned so 0x7fffffff wraps without C overflow.
     * Suppress the GPIO read unless the worker is actually waiting. */
    unsigned ticks=AUDIO_TICKS+1u;
    AUDIO_TICKS=ticks;
    if (AUDIO_WAITING && ((C33_PORTS.pins[1]&8u) || (int)ticks>8))
        (void)native_ros_iset_flg(7,4);
}
C33_ROS_IRQ(native_audio_PlaybackTimerIRQ)

C33_IRQ_BODY(native_audio_DeviceIRQ)
void native_audio_DeviceIRQ_body(void)
{
    /* The device acknowledges by writing a byte, not read-modify-write. */
    C33_INTERRUPT.flags[0]=8u;
    (void)native_ros_iset_flg(7,2);
}
C33_ROS_IRQ(native_audio_DeviceIRQ)
